# IMS 임시 샘플 데이터 넣기. ims_item, ims_stock, ims_stock_log 세 테이블만 다룬다 (HRM 등 다른 테이블은 건드리지 않는다)
# 샘플 내용은 화면과 같은 파일(frontend/public/apis/ims_sample.js)을 읽어서 만든다
# 실행 (backend 폴더에서, .env 에 DB 접속 정보가 있어야 한다)
#   python data/IMS/ims_seed.py            테이블이 없으면 만들고, 비어 있을 때만 샘플을 넣는다
#   python data/IMS/ims_seed.py --reset    IMS 데이터를 모두 지우고 샘플을 다시 넣는다

import asyncio
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.IMS.ims_stock_models import Item, Stock, StockLog

SAMPLE_PATH = BACKEND.parent / "frontend" / "public" / "apis" / "ims_sample.js"


# ims_sample.js 의 "const IMS_SAMPLE = {...};" 에서 {...} 부분(JSON)만 읽는다
def read_sample() -> dict:
    text = SAMPLE_PATH.read_text(encoding="utf-8")
    return json.loads(text[text.index("= {") + 2:text.rindex("}") + 1])


# 오래된 날짜부터 입고 → 주문 예약 → 출고를 차례로 적용해 (지금 재고, 입출고 이력)을 만든다 (ims_api.js 의 makeSample 과 같은 규칙)
def make_stocks(sample: dict, today: date) -> tuple[list[dict], list[dict]]:
    stocks: list[dict] = []
    logs: list[dict] = []
    reserved_orders = set()

    def add_log(log_type: str, day: int, lot: dict, qty: int, **request_no) -> None:
        logs.append({"i_log_type": log_type, "i_item_idx": lot["i_item_idx"], "i_lot_cd": lot["i_lot_cd"], "i_log_qty": qty,
                     "i_log_regi_dt": datetime.combine(today - timedelta(days=day), time()), "i_log_regi_id": "sample", **request_no})

    def lots_of(item_idx: int) -> list[dict]:
        return sorted((s for s in stocks if s["i_item_idx"] == item_idx), key=lambda s: s["i_lot_cd"])

    def available(item_idx: int) -> int:
        return sum(s["i_on_hand"] - s["i_reserved"] for s in lots_of(item_idx))

    for day in range(sample["days"], -1, -1):
        day_cd = (today - timedelta(days=day)).strftime("%Y%m%d")
        inbound = [(i, r) for i, r in enumerate(sample["inbound"]) if r[0] == day]
        for no, (i, (_, item_idx, qty)) in enumerate(inbound, start=1):
            stocks.append({"i_item_idx": item_idx, "i_lot_cd": f"{day_cd}-{no:03d}", "i_on_hand": qty, "i_reserved": 0})
            add_log("IN", day, stocks[-1], qty, s_po_idx=5001 + i)    # 발주번호는 5001부터 차례로
        # 예약: 주문의 모든 품목이 충분할 때만 오래된 로트부터 잡는다
        for order_idx, order_day, _, lines, _ in sample["orders"]:
            if order_day != day or any(available(item_idx) < qty for item_idx, qty in lines):
                continue
            for item_idx, need in lines:
                for lot in lots_of(item_idx):
                    take = min(need, lot["i_on_hand"] - lot["i_reserved"])
                    lot["i_reserved"] += take
                    need -= take
            reserved_orders.add(order_idx)
        # 출고: 예약된 수량을 오래된 로트부터 뺀다
        for order_idx, _, _, lines, ship_day in sample["orders"]:
            if ship_day != day:
                continue
            if order_idx not in reserved_orders:
                raise ValueError(f"샘플 오류: 예약되지 않은 주문 {order_idx} 을 출고할 수 없어요.")
            for item_idx, need in lines:
                for lot in lots_of(item_idx):
                    take = min(need, lot["i_reserved"])
                    if not take:
                        continue
                    lot["i_on_hand"] -= take
                    lot["i_reserved"] -= take
                    need -= take
                    add_log("OUT", day, lot, take, c_order_idx=order_idx)
    return stocks, logs


# 샘플을 DB 에 저장한다. 저장한 (품목 수, 로트 수)를 돌려준다
async def seed(db: AsyncSession) -> tuple[int, int]:
    sample = read_sample()
    stocks, logs = make_stocks(sample, date.today())
    db.add_all(Item(i_item_idx=idx, i_item_nm=nm, i_unit=unit, i_safety_qty=qty, i_item_regi_id="sample")
               for idx, nm, unit, qty in sample["items"])
    await db.flush()      # 재고가 품목 번호를 참조하므로 품목을 먼저 보낸다
    db.add_all(Stock(**row) for row in stocks)
    db.add_all(StockLog(**row) for row in logs)
    await db.commit()
    return len(sample["items"]), len(stocks)


async def main(reset: bool) -> None:
    from config.database import AsyncSessionLocal, engine

    async with engine.begin() as conn:
        # checkfirst: 이미 있는 테이블은 그대로 둔다
        await conn.run_sync(lambda c: Item.metadata.create_all(c, tables=[Item.__table__, Stock.__table__, StockLog.__table__], checkfirst=True))
    async with AsyncSessionLocal() as db:
        if reset:
            await db.execute(delete(StockLog))
            await db.execute(delete(Stock))
            await db.execute(delete(Item))
        if await db.scalar(select(func.count()).select_from(Item)):
            print("ims_item 에 이미 데이터가 있어 넣지 않았어요. 지우고 다시 넣으려면 --reset 을 붙이세요.")
        else:
            items, lots = await seed(db)
            print(f"샘플을 넣었어요. 품목 {items}개, 로트 {lots}개")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main("--reset" in sys.argv))
