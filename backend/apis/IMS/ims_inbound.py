# 구매 입고 API 주소 정의: 입고 내역 조회
# 조회만 있다. 입고 처리는 SRM 의 요청을 받아 IMS 백엔드가 한다.

from datetime import date

from fastapi import APIRouter, Depends

from apis.HRM.hrm_auth import require_perm
from schemas.IMS.ims_stock_schemas import InboundOut
from services.IMS.ims_inbound_service import InboundService, get_inbound_service

# 구매 입고 메뉴는 hrm_menu 에 아직 없어서, 같은 입출고 내역인 판매 출고(2003)의 조회 권한을 같이 쓴다
OUTBOUND_MENU = 2003

inbound_router = APIRouter(prefix="/ims/inbounds", tags=["구매 입고"], dependencies=[Depends(require_perm(OUTBOUND_MENU, "VIEW"))])


# 입고 내역 (기간, 품목으로 조회. 최근 순)
@inbound_router.get("", response_model=list[InboundOut])
async def list_inbounds(
    date_from: date | None = None, date_to: date | None = None, i_item_idx: int | None = None,
    service: InboundService = Depends(get_inbound_service),
):
    return await service.list_inbounds(date_from, date_to, i_item_idx)
