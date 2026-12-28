# 권한 변경 이력: 목록 읽기, 수동 입력
# 자동으로 남는 이력은 바꾸는 서비스(hrm_role_service.py, hrm_user_service.py)가 같은 저장에서 만든다

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.HRM.hrm_user_models import PermLog, Role, User
from schemas.HRM.hrm_perm_schemas import PermLogIn
from services.HRM.hrm_comm_service import INVALID_REQUEST, commit_or_409, perm_log
from services.HRM.hrm_role_service import ROLE_NOT_FOUND
from services.HRM.hrm_user_service import USER_NOT_FOUND


class PermLogService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # 수동 입력: 시스템 밖에서 바뀐 권한(DB 직접 수정 등)을 사람이 적어 둔다. 실제 권한은 바꾸지 않고 이력 한 줄만 쌓는다
    async def add_manual_log(self, payload: PermLogIn, by_id: str) -> PermLog:
        # 차단 규칙은 화면이 아니라 여기서 판정한다 (저장 시점에 다시 검사)
        if payload.h_role_nm and payload.h_role_nm == payload.h_after:
            raise HTTPException(status_code=400, detail="권한 그룹과 같은 그룹은 변경 후로 쓸 수 없어요.")
        names = set(await self.db.scalars(select(Role.h_role_nm)))
        if payload.h_after not in names or (payload.h_role_nm and payload.h_role_nm not in names):
            raise HTTPException(status_code=404, detail=ROLE_NOT_FOUND)
        target = None
        if payload.h_target_id:
            target = await self.db.scalar(select(User).where(User.h_user_id == payload.h_target_id))
            if target is None:
                raise HTTPException(status_code=404, detail=USER_NOT_FOUND)
        log = perm_log("MANUAL", by_id, role_nm=payload.h_role_nm or None, target=target,
                       before=payload.h_before or None, after=payload.h_after)
        self.db.add(log)
        await commit_or_409(self.db, INVALID_REQUEST)
        await self.db.refresh(log)
        return log

    # 최근 것부터 limit 건
    async def list_log(self, limit: int) -> list[PermLog]:
        rows = await self.db.scalars(
            select(PermLog).order_by(PermLog.h_log_regi_dt.desc(), PermLog.h_log_idx.desc()).limit(limit))
        return list(rows)


def get_perm_log_service(db: AsyncSession = Depends(get_db)) -> PermLogService:
    return PermLogService(db)
