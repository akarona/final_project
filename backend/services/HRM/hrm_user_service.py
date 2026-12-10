# 직원(hrm_user) 저장/조회/수정/삭제 + 로그인 로직

import asyncio
from typing import get_args

import bcrypt
from fastapi import Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.HRM.hrm_user_models import Menu, Role, RolePermission, User
from schemas.HRM.hrm_user_schemas import Dept, LoginRequest, RoleCreate, UserCreate, UserUpdate

RETIRED = "퇴직"   # 이 상태의 직원은 로그인할 수 없다
CHIEF_DEPT = 90    # 전산 부서 코드


# 전산팀장 = 전산 부서(90) + 팀장급('Y'). 권한 부여·회수와 직원 등록/수정/삭제 가능
def is_chief(user: User) -> bool:
    return user.h_dept_cd == CHIEF_DEPT and user.h_user_lead_yn == "Y"


def hash_password(password: str) -> str:
    # 해시: 원래 비밀번호로 되돌릴 수 없는 값. gensalt 때문에 같은 비밀번호도 매번 다르게 나온다
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode()


# 아이디가 없을 때도 bcrypt 를 한 번 돌려 응답 시간으로 계정 존재 여부를 알 수 없게 한다
_DUMMY_HASH = hash_password("dummy-password")


def verify_password(password: str, hashed: str) -> bool:
    try:
        # 입력한 비밀번호가 저장된 해시와 맞는지 확인
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode())
    except ValueError:
        return False


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ── 조회 ──
    async def list(self, keyword: str | None = None, divi: str | None = None, stat: str | None = None):
        # select(...): SQL 의 SELECT 문을 파이썬으로 작성. where 로 조건을 이어 붙인다
        stmt = select(User).order_by(User.h_user_idx)
        if keyword:
            # | 는 OR. autoescape 는 검색어의 % _ 를 일반 글자로 취급
            stmt = stmt.where(User.h_user_nm.contains(keyword, autoescape=True) | User.h_user_id.contains(keyword, autoescape=True))
        if divi:
            stmt = stmt.where(User.h_user_divi == divi)
        if stat:
            stmt = stmt.where(User.h_user_stat == stat)
        return (await self.db.scalars(stmt)).all()

    async def get(self, h_user_idx: int) -> User:
        # db.get: 기본키(번호)로 1건 조회. 없으면 None
        user = await self.db.get(User, h_user_idx)
        if user is None:
            raise HTTPException(status_code=404, detail="직원을 찾을 수 없어요.")
        return user

    async def get_by_user_id(self, h_user_id: str) -> User | None:
        return await self.db.scalar(select(User).where(User.h_user_id == h_user_id))

    # ── 저장 ──
    async def create(self, payload: UserCreate, regi_id: str | None = None) -> User:
        # model_dump: 입력값을 dict 로 변환 (비밀번호는 제외)
        data = payload.model_dump(exclude={"password"})
        # bcrypt 는 CPU 를 오래 써서 스레드로 넘긴다 (이벤트 루프에서 돌리면 다른 요청이 모두 멈춘다)
        hashed = await asyncio.to_thread(hash_password, payload.password)
        # h_role_dept_cd 는 NOT NULL 이고 항상 h_dept_cd 와 같다
        # **data: dict 의 항목들을 h_user_id=..., h_user_nm=... 처럼 풀어서 넣는다
        user = User(**data, h_role_dept_cd=payload.h_dept_cd, h_pswd=hashed, h_regi_id=regi_id)
        # add 는 저장 예약, commit 때 실제 저장, refresh 는 DB 가 채운 값(번호 등) 다시 읽기
        self.db.add(user)
        await self._commit()
        await self.db.refresh(user)
        return user

    # ── 수정 (보낸 항목만) ──
    async def update(self, h_user_idx: int, payload: UserUpdate, me_idx: int) -> User:
        user = await self.get(h_user_idx)
        # exclude_unset: 요청에 실제로 보낸 항목만 담는다
        changes = payload.model_dump(exclude_unset=True)
        # 본인의 부서·팀장·상태를 바꾸면 스스로 권한·로그인을 잃을 수 있어 막는다
        if h_user_idx == me_idx:
            for key in ("h_dept_cd", "h_user_lead_yn", "h_user_stat"):
                if key in changes and changes[key] != getattr(user, key):
                    raise HTTPException(status_code=400, detail="본인 계정의 부서·팀장·상태는 바꿀 수 없어요.")
        # pop: 값을 꺼내면서 changes 에서는 제거 (비밀번호는 해시해서 따로 저장)
        password = changes.pop("password", None)
        for key in ("h_user_id", "h_user_nm", "h_dept_cd", "h_user_lead_yn"):    # 필수 항목은 비울 수 없다
            if key in changes and changes[key] is None:
                raise HTTPException(status_code=422, detail=f"{key} 는 비울 수 없어요.")
        if "h_dept_cd" in changes and changes["h_dept_cd"] != user.h_dept_cd:
            user.h_role_idx = None                       # 부서를 옮기면 이전 부서의 묶음은 해제 (규칙 7)
            user.h_role_dept_cd = changes["h_dept_cd"]   # 두 부서 컬럼은 항상 같은 값
        # setattr(user, "h_user_nm", 값) 은 user.h_user_nm = 값 과 같다
        for key, value in changes.items():
            setattr(user, key, value)
        if password:
            user.h_pswd = await asyncio.to_thread(hash_password, password)
        await self._commit()
        await self.db.refresh(user)
        return user

    # ── 삭제 ──
    async def delete(self, h_user_idx: int, me_idx: int) -> None:
        if h_user_idx == me_idx:
            raise HTTPException(status_code=400, detail="본인 계정은 삭제할 수 없어요.")
        user = await self.get(h_user_idx)
        await self.db.delete(user)
        await self._commit()

    # ── 로그인 ──
    async def login(self, payload: LoginRequest) -> User:
        user = await self.get_by_user_id(payload.h_user_id)
        # 아이디가 없든 비밀번호가 틀리든 같은 메시지 (계정 존재 여부를 알려주지 않기 위해)
        ok = await asyncio.to_thread(verify_password, payload.password, user.h_pswd if user else _DUMMY_HASH)
        if user is None or not ok:
            raise HTTPException(status_code=401, detail="아이디 또는 비밀번호가 올바르지 않아요.")
        if user.h_user_stat == RETIRED:
            raise HTTPException(status_code=403, detail="로그인할 수 없는 계정이에요.")
        return user

    # @staticmethod: self(객체 상태)를 쓰지 않는 함수
    @staticmethod
    def session_payload(user: User) -> dict:
        return {"idx": user.h_user_idx}

    # 세션 토큰 payload → 직원. 없거나 퇴직이면 None
    async def user_from_session(self, payload: dict | None) -> User | None:
        if not payload or not isinstance(payload.get("idx"), int):
            return None
        user = await self.db.get(User, payload["idx"])
        if user is None or user.h_user_stat == RETIRED:
            return None
        return user

    async def _commit(self) -> None:
        try:
            await self.db.commit()
        # IntegrityError: 중복 같은 DB 규칙 위반
        except IntegrityError:
            # rollback: 실패한 작업을 취소
            await self.db.rollback()
            raise HTTPException(status_code=409, detail="이미 등록된 아이디예요.")


def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(db)

# ───────────────────────── 메뉴 권한 ─────────────────────────
# 기능: ACCESS(접근) VIEW(조회) CREATE(등록) UPDATE(수정). 업무 메뉴에는 DELETE 가 없다 (규칙 4)
# API 는 기능 이름(문자열)을 쓰고, DB(h_perm_func_cd)에는 아래 숫자 코드로 저장한다
FUNC_CD = {"ACCESS": 10, "VIEW": 20, "CREATE": 30, "UPDATE": 40}
# FUNC_CD 를 뒤집은 것: {10: "ACCESS", 20: "VIEW", ...}
FUNC_NM = {cd: nm for nm, cd in FUNC_CD.items()}
# get_args: Literal[...] 안에 적힌 값들을 꺼낸다
DEPTS = set(get_args(Dept))     # 10 영업 / 20 구매 / 30 재무 / 40 관리 / 90 전산

# 권한 관리 메뉴 3개는 묶음 없이 직책으로 판정한다 (규칙 12). DB CHECK 로도 hrm_role_perm 저장이 막혀 있다
PERM_SETUP, PERM_USERS, PERM_LOG = 9001, 9002, 9003
_READ = {"ACCESS", "VIEW"}
PERM_MENUS = {                      # 메뉴코드: (전산팀장, 부서 팀장급). 일반 직원은 전부 없음
    PERM_SETUP: ({"ACCESS", "VIEW", "CREATE", "UPDATE", "DELETE"}, set()),   # 권한 설정
    PERM_USERS: ({"ACCESS", "VIEW", "UPDATE", "DELETE"}, _READ),             # 사용자·권한 목록
    PERM_LOG: (_READ, set()),                                                 # 권한 변경 이력
}

def _fill(funcs: set[str]) -> set[str]:
    # 등록·수정 → 조회, 조회 → 접근이 함께 켜진다 (규칙 6)
    # & 는 교집합: 등록이나 수정이 하나라도 있으면
    if funcs & {"CREATE", "UPDATE"}:
        funcs.add("VIEW")
    if funcs:
        funcs.add("ACCESS")
    return funcs


class PermService:
    def __init__(self, db: AsyncSession):
        self.db = db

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
        granted: dict[int, set[str]] = {}
        if user.h_role_idx:
            rows = await self.db.execute(
                select(RolePermission.h_menu_cd, RolePermission.h_perm_func_cd).where(RolePermission.h_role_idx == user.h_role_idx))
            for menu_cd, func_cd in rows:
                if func_cd in FUNC_NM:
                    # setdefault: 이 메뉴가 처음이면 빈 집합을 만든 뒤 기능을 추가
                    granted.setdefault(menu_cd, set()).add(FUNC_NM[func_cd])
        lead = user.h_user_lead_yn == "Y"
        result: dict[int, set[str]] = {}
        for menu_cd, menu in menus.items():
            if menu_cd in PERM_MENUS:
                chief, lead_funcs = PERM_MENUS[menu_cd]
                # 전산팀장이면 chief, 아니고 팀장이면 lead_funcs, 둘 다 아니면 빈 값
                funcs = set(chief if is_chief(user) else lead_funcs if lead else ())
            # 담당 부서가 없는 메뉴(대분류)에는 기능이 없다
            elif menu.h_menu_dept_cd is None or menu.h_menu_dept_cd != user.h_dept_cd:
                funcs = set()                       # 소속 부서 메뉴만 (규칙 2)
            else:
                funcs = granted.get(menu_cd, set()) | (_READ if lead else set())   # 팀장 고정 (규칙 3)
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

    async def create_role(self, payload: RoleCreate, regi_id: str | None = None) -> Role:
        role = Role(h_role_dept_cd=payload.h_role_dept_cd, h_role_nm=payload.h_role_nm, h_role_regi_id=regi_id)
        self.db.add(role)
        await self._commit("이미 있는 묶음 이름이에요.")
        await self.db.refresh(role)
        return role

    async def role_perms(self, h_role_idx: int) -> dict[int, list[str]]:
        await self._role(h_role_idx)
        rows = await self.db.execute(
            select(RolePermission.h_menu_cd, RolePermission.h_perm_func_cd).where(RolePermission.h_role_idx == h_role_idx))
        result: dict[int, list[str]] = {}
        for menu_cd, func_cd in rows:
            if func_cd in FUNC_NM:
                result.setdefault(menu_cd, []).append(FUNC_NM[func_cd])
        return result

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
        await self.db.execute(delete(RolePermission).where(RolePermission.h_role_idx == h_role_idx))
        for menu_cd, funcs in perms.items():
            for func in _fill(set(funcs)):
                self.db.add(RolePermission(
                    h_role_idx=h_role_idx, h_menu_cd=menu_cd, h_perm_func_cd=FUNC_CD[func],
                    h_role_dept_cd=role.h_role_dept_cd, h_perm_regi_id=regi_id))
        await self._commit()
        return await self.role_perms(h_role_idx)

    # 배정된 직원이 있으면 삭제 불가 (규칙 11). FK 에 cascade 가 없어 권한 행을 먼저 지운다
    async def delete_role(self, h_role_idx: int) -> None:
        role = await self._role(h_role_idx)
        if await self.db.scalar(select(User.h_user_idx).where(User.h_role_idx == h_role_idx).limit(1)):
            raise HTTPException(status_code=409, detail="배정된 직원이 있어 삭제할 수 없어요. 먼저 배정을 바꾸세요.")
        await self.db.execute(delete(RolePermission).where(RolePermission.h_role_idx == h_role_idx))
        await self.db.delete(role)
        await self._commit()

    # 직원에게 묶음 배정/해제. 권한은 요청마다 DB 에서 읽으므로 바로 적용된다 (세션 삭제 불필요)
    async def assign_role(self, h_user_idx: int, h_role_idx: int | None, me_idx: int) -> None:
        if h_user_idx == me_idx:
            raise HTTPException(status_code=400, detail="본인 계정의 권한은 바꿀 수 없어요.")   # 규칙 5
        user = await self.db.get(User, h_user_idx)
        if user is None:
            raise HTTPException(status_code=404, detail="직원을 찾을 수 없어요.")
        if h_role_idx is not None and (await self._role(h_role_idx)).h_role_dept_cd != user.h_dept_cd:
            raise HTTPException(status_code=400, detail="직원의 부서와 같은 부서의 묶음만 배정할 수 있어요.")   # 규칙 2
        user.h_role_idx = h_role_idx
        await self._commit()

    async def _commit(self, conflict: str = "처리할 수 없는 요청이에요.") -> None:
        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise HTTPException(status_code=409, detail=conflict)


def get_perm_service(db: AsyncSession = Depends(get_db)) -> PermService:
    return PermService(db)
