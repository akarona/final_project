# 권한 API 주소 정의: 내 메뉴 / 업무권한관리(권한 그룹) / 업무권한사용자관리(그룹의 직원) / 권한 변경 이력
# 그룹을 바꾸는 일은 전산팀장만, 목록 보기는 팀장급도 가능하다

from fastapi import APIRouter, Depends, Query

from apis.HRM.hrm_auth import get_current_user, require_perm
from models.HRM.hrm_user_models import User
from schemas.HRM.hrm_perm_schemas import (
    MenuNode, PermLogIn, PermLogOut, RoleNameIn, RoleOut, RolePermsIn, RoleUsersIn, RoleUsersOut,
)
from services.HRM.hrm_perm_log_service import PermLogService, get_perm_log_service
from services.HRM.hrm_perm_service import PERM_LOG, PERM_SETUP, PERM_USERS, PermService, get_perm_service
from services.HRM.hrm_role_service import RoleService, get_role_service

perm_router = APIRouter(prefix="/hrm/perm", tags=["권한"], dependencies=[Depends(get_current_user)])


# 내가 쓸 수 있는 메뉴와 기능 → 프론트 왼쪽 메뉴 구성에 사용
@perm_router.get("/menus", response_model=list[MenuNode])
async def my_menus(user: User = Depends(get_current_user), perm: PermService = Depends(get_perm_service)):
    return await perm.menu_tree(user)


# ── 업무권한관리 ──
# 그룹 목록 (권한, 인원 포함). 두 화면이 같이 쓴다
@perm_router.get("/roles", response_model=list[RoleOut])
async def list_roles(
    # 매개변수 이름 _ : 값은 안 쓰고 권한 검사만 하겠다는 뜻
    _: User = Depends(require_perm(PERM_USERS, "VIEW")),
    service: RoleService = Depends(get_role_service),
):
    return await service.list_roles()


@perm_router.post("/roles", response_model=RoleOut, status_code=201)
async def create_role(
    payload: RoleNameIn, me: User = Depends(require_perm(PERM_SETUP, "CREATE")),
    service: RoleService = Depends(get_role_service),
):
    return await service.create(payload.h_role_nm, me.h_user_id)


# 이름 바꾸기
@perm_router.patch("/roles/{h_role_idx}", response_model=RoleOut)
async def rename_role(
    h_role_idx: int, payload: RoleNameIn, me: User = Depends(require_perm(PERM_SETUP, "UPDATE")),
    service: RoleService = Depends(get_role_service),
):
    return await service.rename(h_role_idx, payload.h_role_nm, me.h_user_id)


# 체크한 권한 저장 (통째로 교체)
@perm_router.put("/roles/{h_role_idx}/perms", response_model=RoleOut)
async def set_role_perms(
    h_role_idx: int, payload: RolePermsIn, me: User = Depends(require_perm(PERM_SETUP, "UPDATE")),
    service: RoleService = Depends(get_role_service),
):
    return await service.set_perms(h_role_idx, payload.perms, me.h_user_id)


@perm_router.delete("/roles/{h_role_idx}", status_code=204)
async def delete_role(
    h_role_idx: int, me: User = Depends(require_perm(PERM_SETUP, "DELETE")),
    service: RoleService = Depends(get_role_service),
):
    await service.delete(h_role_idx, me.h_user_id)


# ── 업무권한사용자관리 ──
# 직원 목록은 GET /hrm/user 를 쓴다 (h_role_idx 로 어느 그룹인지 알 수 있다)
@perm_router.post("/roles/{h_role_idx}/users", response_model=RoleUsersOut)
async def add_role_users(
    h_role_idx: int, payload: RoleUsersIn, me: User = Depends(require_perm(PERM_USERS, "UPDATE")),
    service: RoleService = Depends(get_role_service),
):
    return await service.add_users(h_role_idx, payload.user_ids, me.h_user_idx, me.h_user_id)


# 여러 명을 한 번에 빼야 해서 DELETE 대신 POST 로 번호 목록을 받는다
@perm_router.post("/roles/{h_role_idx}/users/remove", response_model=RoleUsersOut)
async def remove_role_users(
    h_role_idx: int, payload: RoleUsersIn, me: User = Depends(require_perm(PERM_USERS, "DELETE")),
    service: RoleService = Depends(get_role_service),
):
    return await service.remove_users(h_role_idx, payload.user_ids, me.h_user_idx, me.h_user_id)


# ── 권한 변경 이력 ──
# 이력은 바꾸는 API 가 저장할 때 자동으로 쌓인다. 시스템 밖에서 바뀐 것은 POST 로 직접 적는다(전산팀장). 고치거나 지우는 API 는 없다
# 목록은 최근 것부터 limit 건
@perm_router.get("/log", response_model=list[PermLogOut])
async def list_perm_log(
    limit: int = Query(200, ge=1, le=500), _: User = Depends(require_perm(PERM_LOG, "VIEW")),
    service: PermLogService = Depends(get_perm_log_service),
):
    return await service.list_log(limit)


@perm_router.post("/log", response_model=PermLogOut, status_code=201)
async def add_perm_log(
    payload: PermLogIn, me: User = Depends(require_perm(PERM_LOG, "CREATE")),
    service: PermLogService = Depends(get_perm_log_service),
):
    return await service.add_manual_log(payload, me.h_user_id)
