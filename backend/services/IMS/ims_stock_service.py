# 재고(ims_stock) 조회 로직: 로트별 재고, 안전재고 미달 품목

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.IMS.ims_stock_models import Stock
from schemas.IMS.ims_stock_schemas import ItemOut
from services.IMS.ims_item_service import ItemService


class StockService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # 로트별 재고. 다 나간 로트(현재고 0)는 빼고, 품목마다 오래된 로트부터 보여준다
    async def list_stocks(self, i_item_idx: int | None = None) -> list[Stock]:
        stmt = select(Stock).where(Stock.i_on_hand > 0).order_by(Stock.i_item_idx, Stock.i_lot_cd)
        if i_item_idx is not None:
            stmt = stmt.where(Stock.i_item_idx == i_item_idx)
        return list(await self.db.scalars(stmt))

    # 안전재고 미달 품목. 미달 기준(low_yn)은 품목 목록과 같은 계산을 쓴다
    async def list_alerts(self) -> list[ItemOut]:
        items = await ItemService(self.db).list_items()
        return [item for item in items if item.low_yn == "Y"]


def get_stock_service(db: AsyncSession = Depends(get_db)) -> StockService:
    return StockService(db)
