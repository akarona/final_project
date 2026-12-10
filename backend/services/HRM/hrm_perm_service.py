# 메뉴 권한 로직: 내 메뉴 판정 + 권한 묶음 관리/배정

from fastapi import Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.HRM.hrm_user_models import Menu, Role, RolePermission, User
from schemas.HRM.hrm_user_schemas import RoleCreate
from services.HRM.hrm_common import commit_or_409, find_user, is_chief

# 기능: ACCESS(접근) VIEW(조회) CREATE(등록) UPDATE(수정). 업무 메뉴에는 DELETE 가 없다 (규칙 4)
# API 는 기능 이름(문자열)을 쓰고, DB(h_perm_func_cd)에는 아래 숫자 코드로 저장한다
FUNC_CD = {"ACCESS": 10, "VIEW": 20, "CREATE": 30, "UPDATE": 40}
# FUNC_CD 를 뒤집은 것: {10: "ACCESS", 20: "VIEW", ...}
FUNC_NM = {cd: nm for nm, cd in FUNC_CD.items()}

# 권한 관리 메뉴 3개는 묶음 없이 직책으로 판정한다 (규칙 12). DB CHECK 로도 hrm_role_perm 저장이 막혀 있다
PERM_SETUP, PERM_USERS, PERM_LOG = 9001, 9002, 9003
_READ = {"ACCESS", "VIEW"}
PERM_MENUS = {                      # 메뉴코드: (전산팀장, 부서 팀장급). 일반 직원은 전부 없음
    PERM_SETUP: ({"ACCESS", "VIEW", "CREATE", "UPDATE", "DELETE"}, set()),   # 권한 설정
    PERM_USERS: ({"ACCESS", "VIEW", "UPDATE", "DELETE"}, _READ),             # 사용자·권한 목록
    PERM_LOG: (_READ, set()),                                                 # 권한 변경 이력
}

INVALID_REQUEST = "처리할 수 없는 요청이에요."


def _fill(funcs: set[str]) -> set[str]:
    # 등록·수정 → 조회, 조회 → 접근이 함께 켜진다 (규칙 6)
    # & 는 교집합: 등록이나 수정이 하나라도 있으면
    if funcs & {"CREATE", "UPDATE"}:
        funcs.add("VIEW")
    if funcs:
        funcs.add("ACCESS")
    return funcs


# 직원이 메뉴 하나에서 쓸 수 있는 기능. granted 는 배정된 묶음이 이 메뉴에 준 기능
def _menu_funcs(user: User, menu: Menu, granted: list[str]) -> set[str]:
    lead = user.h_user_lead_yn == "Y"
    if menu.h_menu_cd in PERM_MENUS:
        chief_funcs, lead_funcs = PERM_MENUS[menu.h_menu_cd]
        if is_chief(user):
            return set(chief_funcs)
        return set(lead_funcs) if lead else set()
    # 소속 부서 메뉴만 (규칙 2). 담당 부서가 없는 메뉴(대분류)에는 기능이 없다
    if menu.h_menu_dept_cd is None or menu.h_menu_dept_cd != user.h_dept_cd:
        return set()
    return set(granted) | (_READ if lead else set())   # 팀장 고정 (규칙 3)


class PermService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ── 내 메뉴 ──
    # 사용 중인 메뉴를 hrm_menu 에서 읽어 {메뉴코드: Menu} 로 돌려준다 (h_sort_no 순서)
    async def menus(self) -> dict[int, Menu]:
        rows = await self.db.scalars(
            select(Menu).where(Menu.h_menu_use_yn == "Y").order_by(Menu.h_sort_no, Menu.h_menu_cd))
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
        granted = await self._granted(user.h_role_idx) if user.h_role_idx else {}
        result: dict[int, set[str]] = {}
        for menu_cd, menu in menus.items():
            funcs = _menu_funcs(user, menu, granted.get(menu_cd, []))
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

    # ── 묶음 관리 (전산팀장) ──
    async def _role(self, h_role_idx: int) -> Role:
        role = await self.db.get(Role, h_role_idx)
        if role is None:
            raise HTTPException(status_code=404, detail="권한 묶음을 찾을 수 없어요.")
        return role

    # 묶음에 담긴 권한을 {메뉴코드: [기능 이름]} 으로 읽는다
    async def _granted(self, h_role_idx: int) -> dict[int, list[str]]:
        rows = await self.db.execute(
            select(RolePermission.h_menu_cd, RolePermission.h_perm_func_cd)
            .where(RolePermission.h_role_idx == h_role_idx))
        result: dict[int, list[str]] = {}
        for menu_cd, func_cd in rows:
            if func_cd in FUNC_NM:
                # setdefault: 이 메뉴가 처음이면 빈 목록을 만든 뒤 기능을 추가
                result.setdefault(menu_cd, []).append(FUNC_NM[func_cd])
        return result

    async def _delete_perms(self, h_role_idx: int) -> None:
        await self.db.execute(delete(RolePermission).where(RolePermission.h_role_idx == h_role_idx))

    async def create_role(self, payload: RoleCreate, regi_id: str | None = None) -> Role:
        role = Role(h_role_dept_cd=payload.h_role_dept_cd, h_role_nm=payload.h_role_nm, h_role_regi_id=regi_id)
        self.db.add(role)
        await commit_or_409(self.db, "이미 있는 묶음 이름이에요.")
        await self.db.refresh(role)
        return role

    async def role_perms(self, h_role_idx: int) -> dict[int, list[str]]:
        await self._role(h_role_idx)    # 없는 묶음이면 404
        return await self._granted(h_role_idx)

    # 묶음의 권한을 통째로 교체. 자기 부서의 업무 메뉴만 담을 수 있다 (규칙 2, 12)
    async def set_role_perms(
        self, h_role_idx: int, perms: dict[int, list[str]], regi_id: str | None = None,
    ) -> dict[int, list[str]]:
        role = await self._role(h_role_idx)
        menus = await self.menus()
        for menu_cd in perms:
            menu = menus.get(menu_cd)
            if menu is None or menu_cd in PERM_MENUS or menu.h_menu_dept_cd != role.h_role_dept_cd:
                raise HTTPException(status_code=400, detail="이 부서의 업무 메뉴만 담을 수 있어요.")
        # 기존 권한을 모두 지우고 새로 넣는다 (commit 전까지는 확정되지 않음)
        await self._delete_perms(h_role_idx)
        for menu_cd, funcs in perms.items():
            for func in _fill(set(funcs)):
                self.db.add(RolePermission(
                    h_role_idx=h_role_idx, h_menu_cd=menu_cd, h_perm_func_cd=FUNC_CD[func],
                    h_role_dept_cd=role.h_role_dept_cd, h_perm_regi_id=regi_id))
        await commit_or_409(self.db, INVALID_REQUEST)
        return await self.role_perms(h_role_idx)

    # 배정된 직원이 있으면 삭제 불가 (규칙 11). FK 에 cascade 가 없어 권한 행을 먼저 지운다
    async def delete_role(self, h_role_idx: int) -> None:
        role = await self._role(h_role_idx)
        if await self.db.scalar(select(User.h_user_idx).where(User.h_role_idx == h_role_idx).limit(1)):
            raise HTTPException(status_code=409, detail="배정된 직원이 있어 삭제할 수 없어요. 먼저 배정을 바꾸세요.")
        await self._delete_perms(h_role_idx)
        await self.db.delete(role)
        await commit_or_409(self.db, INVALID_REQUEST)

    # 직원에게 묶음 배정/해제. 권한은 요청마다 DB 에서 읽으므로 바로 적용된다 (세션 삭제 불필요)
    async def assign_role(self, h_user_idx: int, h_role_idx: int | None, me_idx: int) -> None:
        if h_user_idx == me_idx:
            raise HTTPException(status_code=400, detail="본인 계정의 권한은 바꿀 수 없어요.")   # 규칙 5
        user = await find_user(self.db, h_user_idx)
        if h_role_idx is not None and (await self._role(h_role_idx)).h_role_dept_cd != user.h_dept_cd:
            raise HTTPException(status_code=400, detail="직원의 부서와 같은 부서의 묶음만 배정할 수 있어요.")   # 규칙 2
        user.h_role_idx = h_role_idx
        await commit_or_409(self.db, INVALID_REQUEST)


def get_perm_service(db: AsyncSession = Depends(get_db)) -> PermService:
    return PermService(db)
