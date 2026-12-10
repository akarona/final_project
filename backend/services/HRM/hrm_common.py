# 직원 서비스와 권한 서비스가 같이 쓰는 함수

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models.HRM.hrm_user_models import User

CHIEF_DEPT = 90    # 전산 부서 코드


# 전산팀장 = 전산 부서(90) + 팀장급('Y'). 권한 부여·회수와 직원 등록/수정/삭제 가능
def is_chief(user: User) -> bool:
    return user.h_dept_cd == CHIEF_DEPT and user.h_user_lead_yn == "Y"


async def find_user(db: AsyncSession, h_user_idx: int) -> User:
    # db.get: 기본키(번호)로 1건 조회. 없으면 None
    user = await db.get(User, h_user_idx)
    if user is None:
        raise HTTPException(status_code=404, detail="직원을 찾을 수 없어요.")
    return user


# 저장을 확정한다. DB 규칙(중복 등)을 어기면 conflict 메시지로 409 응답
async def commit_or_409(db: AsyncSession, conflict: str) -> None:
    try:
        await db.commit()
    # IntegrityError: 중복 같은 DB 규칙 위반
    except IntegrityError:
        # rollback: 실패한 작업을 취소
        await db.rollback()
        raise HTTPException(status_code=409, detail=conflict)
