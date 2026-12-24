# 권한 로직
#  PermService: 직원이 어떤 메뉴에서 무엇을 할 수 있는지 판정, 왼쪽 메뉴 구성
#  RoleService: 권한 그룹 만들기·이름 변경·권한 저장·삭제(업무권한관리), 직원 추가·삭제(업무권한사용자관리)
#               바꿀 때마다 같은 저장에서 권한 변경 이력(hrm_perm_log)을 남기고, 이력 목록을 읽는다(권한 변경 이력)

from fastapi import Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.HRM.hrm_user_models import Menu, PermLog, Role, RolePermission, User
from schemas.HRM.hrm_perm_schemas import PermLogIn
from services.HRM.hrm_comm_service import INVALID_REQUEST, NO_ROLE, commit_or_409, flush_or_409, is_chief, perm_log
from services.HRM.hrm_user_service import RETIRED, USER_NOT_FOUND

# 작업: VIEW(조회) CREATE(등록) UPDATE(변경) DELETE(삭제) PROCESS(처리)
# API 는 작업 이름(문자열)을 쓰고, DB(h_perm_func_cd)에는 아래 숫자 코드로 저장한다
FUNC_CD = {"VIEW": 20, "CREATE": 30, "UPDATE": 40, "DELETE": 50, "PROCESS": 60}
# FUNC_CD 를 뒤집은 것: {20: "VIEW", 30: "CREATE", ...}
FUNC_NM = {cd: nm for nm, cd in FUNC_CD.items()}

# 팀장은 자기 부서가 맡은 업무를 그룹이 없어도 항상 조회할 수 있다. {부서코드: {업무코드}}
# 업무코드: 1 시스템 / 2 재무 / 3 영업 / 4 재고 / 5 회계 / 6 협력사. 전산(90)은 맡은 업무가 없다
LEAD_VIEW_BIZ = {
    10: {3},       # 영업팀: 영업
    20: {4, 6},    # 구매팀: 재고, 협력사
    30: {2, 5},    # 재무팀: 재무, 회계
    40: {1},       # 관리팀: 시스템
}

# 사용자추가와 권한 관리 메뉴 3개는 그룹 없이 직책으로 판정한다
# ACCESS 는 DB 에 저장하지 않는 값으로, "메뉴에 들어갈 수 있음"을 뜻한다
USER_ADD = 4002
PERM_SETUP, PERM_USERS, PERM_LOG = 9001, 9002, 9003
_READ = {"ACCESS", "VIEW"}
PERM_MENUS = {                      # 메뉴코드: (전산팀장, 부서 팀장급). 일반 직원은 전부 없음
    USER_ADD: ({"ACCESS", "VIEW", "CREATE"}, set()),                       # 사용자추가 (직원 등록 API 도 전산팀장 전용)
    PERM_SETUP: ({"ACCESS", "VIEW", "CREATE", "UPDATE", "DELETE"}, set()),   # 업무권한관리
    PERM_USERS: ({"ACCESS", "VIEW", "UPDATE", "DELETE"}, _READ),             # 업무권한사용자관리
    PERM_LOG: ({"ACCESS", "VIEW", "CREATE"}, set()),                          # 권한 변경 이력 (CREATE = 수동 입력, 전산팀장만)
}


# 이력에 적을 이름. 업무 코드는 DB 의 h_biz_perm_cd 값과 같다
BIZ_NM = {1: "시스템", 2: "재무", 3: "영업", 4: "재고", 5: "회계", 6: "협력사"}
# 서브권한: 업무마다 하나씩 있는 조회 전용 권한. 코드는 상위 업무 + 10 이고, 정해진 메뉴만 조회할 수 있다
# {서브코드: 조회되는 메뉴코드들}
SUB_VIEW_MENU = {
    11: {4001},         # 시스템: 사원 정보
    12: {3001},         # 재무: 판매대금
    13: {1001},         # 영업: 고객 관리
    14: {2002},         # 재고: 재고 현황
    15: {3003},         # 회계: 수익·비용
    16: {2011, 2015},   # 협력사: 협력사 정보, 발주매입청구(SRM 쪽)
}
SUB_VIEW_ONLY = "서브권한은 조회권한만 줄 수 있어요."
BIZ_NM.update({cd: f"{BIZ_NM[cd - 10]} 서브" for cd in SUB_VIEW_MENU})
FUNC_LABEL = {"VIEW": "조회", "CREATE": "등록", "UPDATE": "변경", "DELETE": "삭제", "PROCESS": "처리"}


# 권한을 이력에 적을 글로 바꾼다. 예: "시스템(조회, 등록) / 영업(조회)". 권한이 없으면 "없음"
def perms_text(perms: dict[int, list[str]] | dict[int, set[str]]) -> str:
    parts = [f"{BIZ_NM.get(biz_cd, biz_cd)}({', '.join(FUNC_LABEL[f] for f in FUNC_CD if f in funcs)})"
             for biz_cd, funcs in sorted(perms.items(), key=lambda p: (p[0] % 10, p[0])) if funcs]   # 업무 바로 뒤에 그 서브
    return " / ".join(parts) or NO_ROLE


# 그룹에 담긴 권한을 {그룹번호: {업무코드: [작업 이름]}} 으로 읽는다. 번호를 안 주면 모든 그룹
async def read_role_perms(db: AsyncSession, h_role_idx: int | None = None) -> dict[int, dict[int, list[str]]]:
    stmt = (select(RolePermission.h_role_idx, RolePermission.h_biz_perm_cd, RolePermission.h_perm_func_cd)
            .order_by(RolePermission.h_biz_perm_cd, RolePermission.h_perm_func_cd))
    if h_role_idx is not None:
        stmt = stmt.where(RolePermission.h_role_idx == h_role_idx)
    result: dict[int, dict[int, list[str]]] = {}
    for role_idx, biz_cd, func_cd in await db.execute(stmt):
        if func_cd in FUNC_NM:
            # setdefault: 처음 나온 키면 빈 값을 만든 뒤 이어서 추가
            result.setdefault(role_idx, {}).setdefault(biz_cd, []).append(FUNC_NM[func_cd])
    return result


# 그룹 하나의 권한 {업무코드: [작업 이름]}. 권한이 없으면 빈 dict
async def read_one_role_perms(db: AsyncSession, h_role_idx: int) -> dict[int, list[str]]:
    return (await read_role_perms(db, h_role_idx)).get(h_role_idx, {})


# 직원이 메뉴 하나에서 쓸 수 있는 기능. granted 는 배정된 그룹의 {업무코드: [작업 이름]}
def _menu_funcs(user: User, menu: Menu, granted: dict[int, list[str]]) -> set[str]:
    lead = user.h_user_lead_yn == "Y"
    if menu.h_menu_cd in PERM_MENUS:
        chief_funcs, lead_funcs = PERM_MENUS[menu.h_menu_cd]
        if is_chief(user):
            return set(chief_funcs)
        return set(lead_funcs) if lead else set()
    # 업무 코드가 없는 메뉴(대분류)에는 기능이 없다
    if menu.h_biz_perm_cd is None:
        return set()
    funcs = set(granted.get(menu.h_biz_perm_cd, []))
    if lead and menu.h_biz_perm_cd in LEAD_VIEW_BIZ.get(user.h_dept_cd, set()):
        funcs.add("VIEW")
    # 서브권한은 연결된 메뉴에 조회만 더한다
    if any("VIEW" in granted.get(sub_cd, []) for sub_cd, menu_cds in SUB_VIEW_MENU.items() if menu.h_menu_cd in menu_cds):
        funcs.add("VIEW")
    if funcs:
        funcs.add("ACCESS")
    return funcs


class PermService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # 사용 중인 메뉴를 hrm_menu 에서 읽어 {메뉴코드: Menu} 로 돌려준다 (h_menu_sort_no 순서)
    async def menus(self) -> dict[int, Menu]:
        rows = await self.db.scalars(
            select(Menu).where(Menu.h_menu_use_yn == "Y").order_by(Menu.h_menu_sort_no, Menu.h_menu_cd))
        used = {menu.h_menu_cd: menu for menu in rows}

        # 위로 따라 올라가며 확인: 상위 메뉴가 하나라도 사용 안 함(N)이면 하위 메뉴도 뺀다
        def parents_used(menu: Menu) -> bool:
            seen = set()                            # 데이터가 서로를 상위로 가리켜도 무한 반복하지 않게
            while menu.h_up_menu_cd is not None and menu.h_menu_cd not in seen:
                seen.add(menu.h_menu_cd)
                menu = used.get(menu.h_up_menu_cd)
                if menu is None:
                    return False
            return True

        return {code: menu for code, menu in used.items() if parents_used(menu)}

    # 로그인한 직원이 쓸 수 있는 {메뉴코드: 기능 집합}. 왼쪽 메뉴 구성과 can() 이 같이 쓴다
    async def my_funcs(self, user: User, menus: dict[int, Menu] | None = None) -> dict[int, set[str]]:
        if menus is None:
            menus = await self.menus()
        granted = await read_one_role_perms(self.db, user.h_role_idx) if user.h_role_idx else {}
        result: dict[int, set[str]] = {}
        for menu_cd, menu in menus.items():
            funcs = _menu_funcs(user, menu, granted)
            if funcs:
                result[menu_cd] = funcs
        return result

    async def can(self, user: User, menu_cd: int, func: str) -> bool:
        return func in (await self.my_funcs(user)).get(menu_cd, set())

    # 왼쪽 메뉴용 트리: 쓸 수 있는 메뉴와, 그런 메뉴를 가진 대분류만 담는다
    async def menu_tree(self, user: User) -> list[dict]:
        menus = await self.menus()
        mine = await self.my_funcs(user, menus)

        # 재귀: parent 바로 아래 메뉴를 모으고, 각 메뉴의 하위도 같은 방법으로 모은다
        def build(parent: int | None) -> list[dict]:
            nodes = []
            for code, menu in menus.items():
                if menu.h_up_menu_cd != parent:
                    continue
                children = build(code)
                if code in mine or children:
                    nodes.append({"h_menu_cd": code, "h_menu_nm": menu.h_menu_nm,
                                  "funcs": sorted(mine.get(code, ())), "children": children})
            return nodes

        return build(None)


def get_perm_service(db: AsyncSession = Depends(get_db)) -> PermService:
    return PermService(db)


# ════ 권한 그룹 관리 ════
DUPLICATE_NAME = "같은 이름의 그룹이 이미 있어요."
ROLE_NOT_FOUND = "권한 그룹을 찾을 수 없어요."


# 등록·변경·삭제·처리를 켜면 조회도 함께 켜진다 (보지 못하는 자료는 고칠 수 없으므로)
def _with_view(funcs: set[str]) -> set[str]:
    return funcs | {"VIEW"} if funcs else funcs


# 그룹 응답(RoleOut) 한 건
def _role_out(role: Role, perms: dict[int, list[str]], user_count: int) -> dict:
    return {"h_role_idx": role.h_role_idx, "h_role_nm": role.h_role_nm, "perms": perms, "user_count": user_count}


class RoleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _find(self, h_role_idx: int) -> Role:
        role = await self.db.get(Role, h_role_idx)
        if role is None:
            raise HTTPException(status_code=404, detail=ROLE_NOT_FOUND)
        return role

    async def _user_count(self, h_role_idx: int) -> int:
        return await self.db.scalar(select(func.count()).where(User.h_role_idx == h_role_idx))

    # 이력 한 줄을 저장 대기열에 넣는다. 바꾸는 일과 같은 commit 으로 저장되므로 둘 중 하나만 남는 일이 없다
    def _log(self, log_type: str, by_id: str | None, role_idx: int, role_nm: str,
             before: str | None = None, after: str | None = None, target: User | None = None) -> None:
        self.db.add(perm_log(log_type, by_id, role_idx=role_idx, role_nm=role_nm,
                             before=before, after=after, target=target))

    # 그룹 하나를 DB 에서 다시 읽어 응답으로 만든다
    async def _out(self, h_role_idx: int) -> dict:
        role = await self._find(h_role_idx)
        perms = await read_one_role_perms(self.db, h_role_idx)
        return _role_out(role, perms, await self._user_count(h_role_idx))

    # ── 업무권한관리 ──
    # 모든 그룹과 각 그룹의 권한·인원. 그룹마다 따로 묻지 않고 한 번씩만 조회한다
    async def list_roles(self) -> list[dict]:
        roles = (await self.db.scalars(select(Role).order_by(Role.h_role_idx))).all()
        perms = await read_role_perms(self.db)
        # group_by: 그룹 번호별로 직원 수를 센다
        rows = await self.db.execute(
            select(User.h_role_idx, func.count()).where(User.h_role_idx.is_not(None)).group_by(User.h_role_idx))
        counts = dict(rows.all())
        return [_role_out(r, perms.get(r.h_role_idx, {}), counts.get(r.h_role_idx, 0)) for r in roles]

    async def create(self, h_role_nm: str, regi_id: str | None = None) -> dict:
        role = Role(h_role_nm=h_role_nm, h_role_regi_id=regi_id)
        self.db.add(role)
        await flush_or_409(self.db, DUPLICATE_NAME)       # 이력에 적을 그룹 번호를 먼저 받는다
        self._log("ROLE_CREATE", regi_id, role.h_role_idx, h_role_nm, after=h_role_nm)
        await commit_or_409(self.db, DUPLICATE_NAME)
        await self.db.refresh(role)
        return await self._out(role.h_role_idx)

    async def rename(self, h_role_idx: int, h_role_nm: str, updt_id: str) -> dict:
        role = await self._find(h_role_idx)
        old_nm = role.h_role_nm
        role.h_role_nm = h_role_nm
        if self.db.is_modified(role):     # 이름이 실제로 바뀔 때만 수정자와 이력을 남긴다
            role.h_role_updt_id = updt_id
            self._log("ROLE_RENAME", updt_id, h_role_idx, h_role_nm, before=old_nm, after=h_role_nm)
        await commit_or_409(self.db, DUPLICATE_NAME)
        return await self._out(h_role_idx)

    # 그룹의 권한을 통째로 교체. 저장하면 그 그룹을 가진 직원 모두에게 바로 적용된다
    async def set_perms(self, h_role_idx: int, perms: dict[int, list[str]], me_id: str) -> dict:
        role = await self._find(h_role_idx)
        # 화면이 막아도 여기서 다시 검사한다
        if any(biz_cd in SUB_VIEW_MENU and set(funcs) - {"VIEW"} for biz_cd, funcs in perms.items()):
            raise HTTPException(status_code=400, detail=SUB_VIEW_ONLY)
        wanted = {biz_cd: _with_view(set(funcs)) for biz_cd, funcs in perms.items() if funcs}
        saved = await read_one_role_perms(self.db, h_role_idx)
        # 저장된 것과 같으면 아무것도 쓰지 않는다
        if wanted != {biz_cd: set(funcs) for biz_cd, funcs in saved.items()}:
            # 기존 권한을 모두 지우고 새로 넣는다 (commit 전까지는 확정되지 않음)
            await self.db.execute(delete(RolePermission).where(RolePermission.h_role_idx == h_role_idx))
            for biz_cd, funcs in wanted.items():
                for name in funcs:
                    self.db.add(RolePermission(
                        h_role_idx=h_role_idx, h_biz_perm_cd=biz_cd, h_perm_func_cd=FUNC_CD[name],
                        h_perm_regi_id=me_id))
            # 권한은 다른 표에 있어 그룹 행은 바뀌지 않으므로 수정일시를 직접 넣는다
            role.h_role_updt_id = me_id
            role.h_role_updt_dt = func.now()
            self._log("ROLE_PERMS", me_id, h_role_idx, role.h_role_nm,
                      before=perms_text(saved), after=perms_text(wanted))
        await commit_or_409(self.db, INVALID_REQUEST)
        return await self._out(h_role_idx)

    # 사용자가 있는 그룹은 삭제할 수 없다. 권한 줄은 DB 가 같이 지운다 (ON DELETE CASCADE)
    async def delete(self, h_role_idx: int, me_id: str) -> None:
        role = await self._find(h_role_idx)
        count = await self._user_count(h_role_idx)
        if count:
            raise HTTPException(status_code=409, detail=f"이 그룹을 가진 사용자가 {count}명이라 삭제할 수 없어요.")
        self._log("ROLE_DELETE", me_id, h_role_idx, role.h_role_nm,
                  before=perms_text(await read_one_role_perms(self.db, h_role_idx)))
        await self.db.delete(role)
        await commit_or_409(self.db, INVALID_REQUEST)

    # ── 업무권한사용자관리 ──
    # 요청한 직원들을 읽는다. 본인이 들어 있거나 없는 번호가 있으면 아무도 바꾸지 않고 거절
    async def _targets(self, user_ids: list[int], me_idx: int) -> list[User]:
        ids = set(user_ids)
        if me_idx in ids:
            raise HTTPException(status_code=400, detail="본인 계정의 권한은 바꿀 수 없어요.")
        users = (await self.db.scalars(select(User).where(User.h_user_idx.in_(ids)))).all()
        if len(users) != len(ids):
            raise HTTPException(status_code=404, detail=USER_NOT_FOUND)
        return list(users)

    # 직원들을 그룹에 추가. 한 사람은 그룹이 하나라서, 다른 그룹에 있던 사람은 옮겨진다
    async def add_users(self, h_role_idx: int, user_ids: list[int], me_idx: int, updt_id: str) -> dict:
        role = await self._find(h_role_idx)
        users = await self._targets(user_ids, me_idx)
        if any(u.h_user_stat == RETIRED for u in users):
            raise HTTPException(status_code=400, detail="퇴직한 직원은 추가할 수 없어요.")
        targets = [u for u in users if u.h_role_idx != h_role_idx]      # 이미 있는 사람은 제외
        moved = sum(1 for u in targets if u.h_role_idx is not None)
        names = dict((await self.db.execute(select(Role.h_role_idx, Role.h_role_nm))).all())   # 이전 그룹 이름
        for user in targets:
            self._log("USER_ADD", updt_id, h_role_idx, role.h_role_nm, target=user,
                      before=names.get(user.h_role_idx, NO_ROLE), after=role.h_role_nm)
            user.h_role_idx = h_role_idx
            user.h_user_updt_id = updt_id
        await commit_or_409(self.db, INVALID_REQUEST)
        return {"changed": len(targets), "moved": moved}

    # 직원들을 그룹에서 뺀다. 이 그룹이 아닌 사람은 그대로 둔다
    async def remove_users(self, h_role_idx: int, user_ids: list[int], me_idx: int, updt_id: str) -> dict:
        role = await self._find(h_role_idx)
        targets = [u for u in await self._targets(user_ids, me_idx) if u.h_role_idx == h_role_idx]
        for user in targets:
            self._log("USER_REMOVE", updt_id, h_role_idx, role.h_role_nm, target=user,
                      before=role.h_role_nm, after=NO_ROLE)
            user.h_role_idx = None
            user.h_user_updt_id = updt_id
        await commit_or_409(self.db, INVALID_REQUEST)
        return {"changed": len(targets)}

    # ── 권한 변경 이력 ──
    # 수동 입력: 시스템 밖에서 바뀐 권한(DB 직접 수정 등)을 사람이 적어 둔다. 실제 권한은 바꾸지 않고 이력 한 줄만 쌓는다
    async def add_manual_log(self, payload: PermLogIn, by_id: str) -> PermLog:
        # 차단 규칙은 화면이 아니라 여기서 판정한다 (저장 시점에 다시 검사)
        if payload.h_role_nm and payload.h_role_nm == payload.h_after:
            raise HTTPException(status_code=400, detail="권한 그룹과 같은 그룹은 변경 후로 쓸 수 없어요.")
        names = set(await self.db.scalars(select(Role.h_role_nm)))
        if payload.h_after not in names or (payload.h_role_nm and payload.h_role_nm not in names):
            raise HTTPException(status_code=404, detail=ROLE_NOT_FOUND)
        target = None
        if payload.h_target_id:
            target = await self.db.scalar(select(User).where(User.h_user_id == payload.h_target_id))
            if target is None:
                raise HTTPException(status_code=404, detail=USER_NOT_FOUND)
        log = perm_log("MANUAL", by_id, role_nm=payload.h_role_nm or None, target=target,
                       before=payload.h_before or None, after=payload.h_after)
        self.db.add(log)
        await commit_or_409(self.db, INVALID_REQUEST)
        await self.db.refresh(log)
        return log

    # 최근 것부터 limit 건
    async def list_log(self, limit: int) -> list[PermLog]:
        rows = await self.db.scalars(
            select(PermLog).order_by(PermLog.h_log_regi_dt.desc(), PermLog.h_log_idx.desc()).limit(limit))
        return list(rows)


def get_role_service(db: AsyncSession = Depends(get_db)) -> RoleService:
    return RoleService(db)
