# 재고(ims_stock) API 주소 정의: 로트별 재고, 안전재고 미달 알림
# 조회만 있다. 재고 수량은 입고·예약·출고 처리로만 바뀐다.

from fastapi import APIRouter, Depends

from apis.HRM.hrm_auth import require_perm
from schemas.IMS.ims_stock_schemas import ItemOut, StockOut
from services.IMS.ims_stock_service import StockService, get_stock_service

STOCK_MENU = 2002   # 재고 현황 (DB 의 hrm_menu.h_menu_cd 와 같다)

# dependencies: 이 라우터의 모든 API 는 실행 전에 재고 현황 조회 권한부터 확인한다
stock_router = APIRouter(prefix="/ims/stocks", tags=["재고"], dependencies=[Depends(require_perm(STOCK_MENU, "VIEW"))])


# 로트별 현재고·예약·가용수량 (i_item_idx 를 보내면 그 품목만)
@stock_router.get("", response_model=list[StockOut])
async def list_stocks(i_item_idx: int | None = None, service: StockService = Depends(get_stock_service)):
    return await service.list_stocks(i_item_idx)


# 안전재고 미달 품목: 전체 로트의 가용수량 합계 < 안전재고
@stock_router.get("/alerts", response_model=list[ItemOut])
async def list_alerts(service: StockService = Depends(get_stock_service)):
    return await service.list_alerts()
