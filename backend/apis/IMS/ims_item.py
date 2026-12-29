# 품목(ims_item) API 주소 정의: 품목 조회/등록/수정
# 권한은 HRM 에서 관리한다. 재고 업무(4)의 등록·변경 권한이 있는 직원만 품목을 등록·수정할 수 있다.

from fastapi import APIRouter, Depends, HTTPException

from apis.HRM.hrm_auth import get_current_user, require_perm
from models.HRM.hrm_user_models import User
from schemas.IMS.ims_stock_schemas import ItemCreate, ItemOut, ItemUpdate, Unit
from services.HRM.hrm_perm_service import PermService, get_perm_service
from services.IMS.ims_item_service import ItemService, get_item_service

ITEM_MENU = 2001   # 품목 관리 (DB 의 hrm_menu.h_menu_cd 와 같다)
STOCK_MENU = 2002  # 재고 현황

item_router = APIRouter(prefix="/ims/items", tags=["품목"])


# 재고 현황 화면도 품목 목록을 쓰므로, 두 메뉴 중 하나라도 조회할 수 있으면 통과. 판정은 HRM 의 PermService 가 한다
async def require_item_view(user: User = Depends(get_current_user), perm: PermService = Depends(get_perm_service)) -> User:
    funcs = await perm.my_funcs(user)
    if not any("VIEW" in funcs.get(menu_cd, set()) for menu_cd in (ITEM_MENU, STOCK_MENU)):
        raise HTTPException(status_code=403, detail="권한이 없어요.")
    return user


# 품목 목록 (품목명 검색, 단위 필터)
@item_router.get("", response_model=list[ItemOut], dependencies=[Depends(require_item_view)])
async def list_items(
    keyword: str | None = None, unit: Unit | None = None,
    service: ItemService = Depends(get_item_service),
):
    return await service.list_items(keyword, unit)


# 품목 등록: 등록자(i_item_regi_id)는 로그인한 직원으로 기록
@item_router.post("", response_model=ItemOut, status_code=201)
async def create_item(
    payload: ItemCreate, me: User = Depends(require_perm(ITEM_MENU, "CREATE")),
    service: ItemService = Depends(get_item_service),
):
    return await service.create(payload, regi_id=me.h_user_id)


# 품목 수정 (보낸 항목만 바뀜. 재고 수량은 바꿀 수 없다)
@item_router.patch("/{i_item_idx}", response_model=ItemOut)
async def update_item(
    i_item_idx: int, payload: ItemUpdate, me: User = Depends(require_perm(ITEM_MENU, "UPDATE")),
    service: ItemService = Depends(get_item_service),
):
    return await service.update(i_item_idx, payload, updt_id=me.h_user_id)
