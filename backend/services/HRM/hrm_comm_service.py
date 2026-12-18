# 여러 파일이 같이 쓰는 것: 전산팀장 판정, 저장 확정

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models.HRM.hrm_user_models import User

CHIEF_DEPT = 90    # 전산 부서 코드
NO_ROLE = "없음"   # 권한 그룹이 없는 상태를 이력에 적는 글
INVALID_REQUEST = "처리할 수 없는 요청이에요."


# 전산팀장 = 전산 부서(90) + 팀장급('Y'). 권한 부여·회수와 직원 등록/수정/삭제 가능
def is_chief(user: User) -> bool:
    return user.h_dept_cd == CHIEF_DEPT and user.h_user_lead_yn == "Y"


# 저장을 확정한다. DB 규칙(중복 등)을 어기면 conflict 메시지로 409 응답
async def commit_or_409(db: AsyncSession, conflict: str) -> None:
    try:
        await db.commit()
    # IntegrityError: 중복 같은 DB 규칙 위반
    except IntegrityError:
        # rollback: 실패한 작업을 취소
        await db.rollback()
        raise HTTPException(status_code=409, detail=conflict)


# 확정(commit)하기 전에 DB 로 먼저 보내, 자동으로 붙는 번호를 받는다. 실패하면 commit_or_409 처럼 409 응답
async def flush_or_409(db: AsyncSession, conflict: str) -> None:
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail=conflict)
