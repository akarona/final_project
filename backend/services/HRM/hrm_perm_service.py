# 권한 판정: 직원이 어떤 메뉴에서 무엇을 할 수 있는지, 왼쪽 메뉴 구성, 그룹에 담긴 권한 읽기
# 권한 그룹 관리는 hrm_role_service.py, 권한 변경 이력은 hrm_perm_log_service.py

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.HRM.hrm_user_models import Menu, RolePermission, User
from services.HRM.hrm_comm_service import is_chief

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


# 서브권한: 업무마다 하나씩 있는 조회 전용 권한. 코드는 상위 업무 + 10 이고, 정해진 메뉴만 조회할 수 있다
# {서브코드: 조회되는 메뉴코드들}
SUB_VIEW_MENU = {
    11: {4001},         # 시스템: 사원 정보
    12: {3004},         # 재무: 대금 지급
    13: {1001},         # 영업: 고객 관리
    14: {2002},         # 재고: 재고 현황
    15: {3003},         # 회계: 수익·비용
    16: {2011, 2015},   # 협력사: 협력사 정보, 발주매입청구(SRM 쪽)
}
# 서브권한을 체크해야만 보이는 메뉴. 업무 권한이나 팀장 자동 조회만으로는 보이지 않는다
SUB_REQUIRED_MENU = {3004}   # 대금 지급
SUB_VIEW_ONLY = "서브권한은 조회권한만 줄 수 있어요."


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
    elif menu.h_menu_cd in SUB_REQUIRED_MENU:
        return set()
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
