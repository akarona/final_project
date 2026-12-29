# ims_item(품목) / ims_stock(로트별 재고) / ims_stock_log(입출고 이력) 테이블
# 가용수량은 컬럼으로 저장하지 않고 현재고 - 예약수량으로 계산한다

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from config.database import Base


# 품목 한 개가 한 줄
class Item(Base):
    __tablename__ = "ims_item"

    i_item_idx: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # unique: 같은 품목명을 두 번 등록할 수 없다
    i_item_nm: Mapped[str] = mapped_column(String(100), unique=True)
    i_unit: Mapped[str] = mapped_column(String(10))                                      # 단위: EA / BOX / KG
    i_safety_qty: Mapped[int] = mapped_column(Integer, default=0, server_default="0")    # 안전재고
    i_item_regi_dt: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())
    i_item_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # 수정일시·수정자: 한 번도 수정하지 않았으면 NULL
    i_item_updt_dt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, onupdate=func.now())
    i_item_updt_id: Mapped[str | None] = mapped_column(String(100), nullable=True)


# 품목 × 로트가 한 줄. 수량은 입고·예약·출고 처리로만 바뀐다 (직접 수정하는 API 를 만들지 않는다)
class Stock(Base):
    __tablename__ = "ims_stock"
    # CheckConstraint: 예약수량이 0보다 작거나 현재고보다 많아지는 저장을 DB 가 막는다
    __table_args__ = (CheckConstraint("i_reserved >= 0 AND i_reserved <= i_on_hand", name="ck_ims_stock_qty"),)

    # primary_key 가 2개: 품목 번호와 로트 코드의 조합이 한 행을 구분한다 (복합키)
    i_item_idx: Mapped[int] = mapped_column(ForeignKey("ims_item.i_item_idx"), primary_key=True)
    i_lot_cd: Mapped[str] = mapped_column(String(20), primary_key=True)                  # 예: 20261222-001 (날짜순 = 선입선출 순서)
    i_on_hand: Mapped[int] = mapped_column(Integer, default=0, server_default="0")       # 현재고
    i_reserved: Mapped[int] = mapped_column(Integer, default=0, server_default="0")      # 예약수량

    # 가용수량. @property: stock.available_qty 처럼 괄호 없이 값처럼 읽는다
    @property
    def available_qty(self) -> int:
        return self.i_on_hand - self.i_reserved


# 입출고 이력. 입고·출고가 처리될 때마다 한 줄씩 쌓고 고치거나 지우지 않는다
class StockLog(Base):
    __tablename__ = "ims_stock_log"
    __table_args__ = (CheckConstraint("i_log_qty > 0", name="ck_ims_stock_log_qty"),)

    i_log_idx: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    i_log_type: Mapped[str] = mapped_column(String(3))                                   # IN 입고 / OUT 출고
    i_item_idx: Mapped[int] = mapped_column(ForeignKey("ims_item.i_item_idx"))
    i_lot_cd: Mapped[str] = mapped_column(String(20))
    i_log_qty: Mapped[int] = mapped_column(Integer)                                      # 입고·출고한 수량 (항상 1 이상)
    # 요청한 모듈의 번호. 입고는 SRM 발주번호, 출고는 CRM 주문번호 (두 테이블이 아직 없어 외래키는 걸지 않는다)
    s_po_idx: Mapped[int | None] = mapped_column(Integer, nullable=True)
    c_order_idx: Mapped[int | None] = mapped_column(Integer, nullable=True)
    i_log_regi_dt: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)   # 처리일시
    i_log_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)        # 처리한 직원
