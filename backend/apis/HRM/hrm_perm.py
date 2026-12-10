# 메뉴 권한 API 주소 정의: 내 메뉴 / 권한 묶음 만들기 / 직원에게 배정

from fastapi import APIRouter, Depends

from apis.HRM.deps import get_current_user, require_perm
from models.HRM.hrm_user_models import User
from schemas.HRM.hrm_user_schemas import AssignRole, MenuNode, RoleCreate, RolePermsIn
from services.HRM.hrm_perm_service import PERM_SETUP, PermService, get_perm_service

perm_router = APIRouter(prefix="/hrm/perm", tags=["권한"], dependencies=[Depends(get_current_user)])


# 내가 쓸 수 있는 메뉴와 기능 → 프론트 왼쪽 메뉴 구성에 사용
@perm_router.get("/menus", response_model=list[MenuNode])
async def my_menus(user: User = Depends(get_current_user), perm: PermService = Depends(get_perm_service)):
    return await perm.menu_tree(user)


@perm_router.post("/roles", status_code=201)
async def create_role(
    payload: RoleCreate, me: User = Depends(require_perm(PERM_SETUP, "CREATE")),
    perm: PermService = Depends(get_perm_service),
):
    role = await perm.create_role(payload, me.h_user_id)
    return {"h_role_idx": role.h_role_idx, "h_role_dept_cd": role.h_role_dept_cd, "h_role_nm": role.h_role_nm}


@perm_router.get("/roles/{h_role_idx}", response_model=dict[int, list[str]])
async def get_role_perms(
    # 매개변수 이름 _ : 값은 안 쓰고 권한 검사만 하겠다는 뜻
    h_role_idx: int, _: User = Depends(require_perm(PERM_SETUP, "VIEW")),
    perm: PermService = Depends(get_perm_service),
):
    return await perm.role_perms(h_role_idx)


@perm_router.put("/roles/{h_role_idx}", response_model=dict[int, list[str]])
async def set_role_perms(
    h_role_idx: int, payload: RolePermsIn, me: User = Depends(require_perm(PERM_SETUP, "UPDATE")),
    perm: PermService = Depends(get_perm_service),
):
    return await perm.set_role_perms(h_role_idx, payload.perms, me.h_user_id)


@perm_router.delete("/roles/{h_role_idx}", status_code=204)
async def delete_role(
    h_role_idx: int, _: User = Depends(require_perm(PERM_SETUP, "DELETE")),
    perm: PermService = Depends(get_perm_service),
):
    await perm.delete_role(h_role_idx)


# 직원에게 묶음 배정 (h_role_idx=null 이면 해제)
@perm_router.put("/users/{h_user_idx}/role", status_code=204)
async def assign_role(
    h_user_idx: int, payload: AssignRole, me: User = Depends(require_perm(PERM_SETUP, "UPDATE")),
    perm: PermService = Depends(get_perm_service),
):
    await perm.assign_role(h_user_idx, payload.h_role_idx, me.h_user_idx)
