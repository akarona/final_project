# 품목(ims_item) 조회/등록/수정 로직

from fastapi import Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.IMS.ims_stock_models import Item, Stock
from schemas.IMS.ims_stock_schemas import ItemCreate, ItemOut, ItemUpdate
from services.HRM.hrm_comm_service import commit_or_409

DUPLICATE_ITEM = "이미 등록된 품목명이에요."
ITEM_NOT_FOUND = "품목을 찾을 수 없어요."


# 품목과 수량 합계를 응답 형식으로 바꾼다
def _item_out(item: Item, on_hand: int, reserved: int) -> ItemOut:
    available_qty = on_hand - reserved
    return ItemOut(
        i_item_idx=item.i_item_idx, i_item_nm=item.i_item_nm, i_unit=item.i_unit, i_safety_qty=item.i_safety_qty,
        i_on_hand=on_hand, i_reserved=reserved, available_qty=available_qty,
        low_yn="Y" if available_qty < item.i_safety_qty else "N")


# 품목마다 로트 수량을 더하는 조회문. outerjoin: 재고가 한 번도 없던 품목도 0 으로 나온다
def _items_stmt():
    return (
        select(Item, func.coalesce(func.sum(Stock.i_on_hand), 0), func.coalesce(func.sum(Stock.i_reserved), 0))
        .outerjoin(Stock, Stock.i_item_idx == Item.i_item_idx)
        .group_by(Item.i_item_idx)
        .order_by(Item.i_item_idx))


class ItemService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ── 조회 ──
    async def list_items(self, keyword: str | None = None, unit: str | None = None) -> list[ItemOut]:
        stmt = _items_stmt()
        if keyword:
            # autoescape: 검색어의 % _ 를 일반 글자로 취급
            stmt = stmt.where(Item.i_item_nm.contains(keyword, autoescape=True))
        if unit:
            stmt = stmt.where(Item.i_unit == unit)
        return [_item_out(item, int(on_hand), int(reserved)) for item, on_hand, reserved in await self.db.execute(stmt)]

    async def get(self, i_item_idx: int) -> ItemOut:
        row = (await self.db.execute(_items_stmt().where(Item.i_item_idx == i_item_idx))).one_or_none()
        if row is None:
            raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)
        item, on_hand, reserved = row
        return _item_out(item, int(on_hand), int(reserved))

    # ── 등록 ──
    async def create(self, payload: ItemCreate, regi_id: str) -> ItemOut:
        await self._check_name(payload.i_item_nm)
        item = Item(**payload.model_dump(), i_item_regi_id=regi_id)
        self.db.add(item)
        await commit_or_409(self.db, DUPLICATE_ITEM)
        return await self.get(item.i_item_idx)

    # ── 수정 (보낸 항목만) ──
    async def update(self, i_item_idx: int, payload: ItemUpdate, updt_id: str) -> ItemOut:
        item = await self.db.get(Item, i_item_idx)
        if item is None:
            raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)
        changes = payload.model_dump(exclude_unset=True)
        for key, value in changes.items():
            if value is None:
                raise HTTPException(status_code=422, detail=f"{key} 는 비울 수 없어요.")
        if "i_item_nm" in changes:
            await self._check_name(changes["i_item_nm"], i_item_idx)
        for key, value in changes.items():
            setattr(item, key, value)
        if self.db.is_modified(item):     # 실제로 바뀐 값이 있을 때만 수정자를 남긴다
            item.i_item_updt_id = updt_id
        await commit_or_409(self.db, DUPLICATE_ITEM)
        return await self.get(i_item_idx)

    # 대소문자만 다른 이름도 같은 품목으로 본다. my_idx: 수정 중인 품목 자신은 제외
    async def _check_name(self, i_item_nm: str, my_idx: int | None = None) -> None:
        stmt = select(Item.i_item_idx).where(func.lower(Item.i_item_nm) == i_item_nm.lower())
        if my_idx is not None:
            stmt = stmt.where(Item.i_item_idx != my_idx)
        if await self.db.scalar(stmt.limit(1)) is not None:
            raise HTTPException(status_code=409, detail=DUPLICATE_ITEM)


def get_item_service(db: AsyncSession = Depends(get_db)) -> ItemService:
    return ItemService(db)
