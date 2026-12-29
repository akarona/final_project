# 구매 입고 조회 로직. 입고 내역은 ims_stock_log 에서 입고(IN)만 골라 읽는다

from datetime import date, timedelta

from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.IMS.ims_stock_models import Item, Stock, StockLog
from schemas.IMS.ims_stock_schemas import InboundOut


class InboundService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # 입고 내역 (최근 순). 날짜는 시작일과 종료일을 모두 포함한다
    async def list_inbounds(
        self, date_from: date | None = None, date_to: date | None = None, i_item_idx: int | None = None,
    ) -> list[InboundOut]:
        stmt = (
            select(StockLog.i_log_idx, StockLog.i_log_regi_dt, StockLog.i_log_regi_id, StockLog.s_po_idx,
                   StockLog.i_item_idx, Item.i_item_nm, Item.i_unit, StockLog.i_lot_cd, StockLog.i_log_qty,
                   # coalesce: 로트가 없으면 0
                   func.coalesce(Stock.i_on_hand, 0).label("i_on_hand"))
            .join(Item, Item.i_item_idx == StockLog.i_item_idx)
            .outerjoin(Stock, (Stock.i_item_idx == StockLog.i_item_idx) & (Stock.i_lot_cd == StockLog.i_lot_cd))
            .where(StockLog.i_log_type == "IN")
            .order_by(StockLog.i_log_regi_dt.desc(), StockLog.i_log_idx.desc()))
        if date_from:
            stmt = stmt.where(StockLog.i_log_regi_dt >= date_from)
        if date_to:
            # 종료일 당일의 기록도 나오도록 다음 날 0시 전까지 조회
            stmt = stmt.where(StockLog.i_log_regi_dt < date_to + timedelta(days=1))
        if i_item_idx is not None:
            stmt = stmt.where(StockLog.i_item_idx == i_item_idx)
        # mappings: 한 줄을 {컬럼 이름: 값} 으로 읽는다
        return [InboundOut(**row) for row in (await self.db.execute(stmt)).mappings()]


def get_inbound_service(db: AsyncSession = Depends(get_db)) -> InboundService:
    return InboundService(db)
