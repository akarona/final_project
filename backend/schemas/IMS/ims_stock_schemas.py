# 품목(ims_item) API 요청/응답 형식. 필드 이름은 models/IMS/ims_stock_models.py 의 Item, Stock 과 같다.

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Unit = Literal["EA", "BOX", "KG"]
# strip_whitespace: 앞뒤 공백을 지운 뒤 길이를 검사한다 (공백만 입력하면 422 오류)
ItemName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
# ge / le: 최솟값 / 최댓값 (MySQL INT 의 최댓값)
SafetyQty = Annotated[int, Field(ge=0, le=2_147_483_647)]


# 품목 등록
class ItemCreate(BaseModel):
    i_item_nm: ItemName
    i_unit: Unit
    i_safety_qty: SafetyQty = 0


# 품목 수정: 보낸 항목만 바꾼다. 재고 수량은 여기서 바꿀 수 없다
class ItemUpdate(BaseModel):
    # extra="forbid": i_on_hand 처럼 정해지지 않은 항목을 보내면 422 오류
    model_config = ConfigDict(extra="forbid")

    i_item_nm: ItemName | None = None
    i_unit: Unit | None = None
    i_safety_qty: SafetyQty | None = None


# 품목 응답: 품목 정보 + 전체 로트의 수량 합계
class ItemOut(BaseModel):
    i_item_idx: int
    i_item_nm: str
    i_unit: str
    i_safety_qty: int
    i_on_hand: int          # 현재고 합계
    i_reserved: int         # 예약수량 합계
    available_qty: int      # 가용수량 = 현재고 - 예약수량
    low_yn: str             # 가용수량이 안전재고보다 적으면 'Y'


# 로트별 재고 응답
class StockOut(BaseModel):
    # from_attributes: DB 객체(Stock)를 그대로 이 응답 형식으로 바꿀 수 있게
    model_config = ConfigDict(from_attributes=True)

    i_item_idx: int
    i_lot_cd: str
    i_on_hand: int          # 현재고
    i_reserved: int         # 예약수량
    available_qty: int      # 가용수량 = 현재고 - 예약수량


# 구매 입고 내역 응답
class InboundOut(BaseModel):
    i_log_idx: int
    i_log_regi_dt: datetime         # 입고일시
    i_log_regi_id: str | None       # 처리한 직원
    s_po_idx: int | None            # SRM 발주번호
    i_item_idx: int
    i_item_nm: str
    i_unit: str
    i_lot_cd: str
    i_log_qty: int                  # 입고수량
    i_on_hand: int                  # 이 로트에 지금 남은 수량
