# 직원(hrm_user) 저장/조회/수정/삭제 + 로그인 로직

import asyncio

import bcrypt
from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import get_db
from models.HRM.hrm_user_models import PermLog, Role, User
from schemas.HRM.hrm_user_schemas import LoginRequest, UserCreate, UserUpdate
from services.HRM.hrm_comm_service import INVALID_REQUEST, NO_ROLE, commit_or_409

RETIRED = "퇴직"   # 이 상태의 직원은 로그인할 수 없다
DUPLICATE_ID = "이미 등록된 아이디예요."
USER_NOT_FOUND = "직원을 찾을 수 없어요."

SELF_LOCKED_FIELDS = ("h_dept_cd", "h_user_lead_yn", "h_user_stat")          # 본인은 못 바꾸는 항목
REQUIRED_FIELDS = ("h_user_id", "h_user_nm", "h_dept_cd", "h_user_lead_yn")  # 비울 수 없는 항목


def hash_password(password: str) -> str:
    # 해시: 원래 비밀번호로 되돌릴 수 없는 값. gensalt 때문에 같은 비밀번호도 매번 다르게 나온다
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode()


# 아이디가 없을 때도 bcrypt 를 한 번 돌려 응답 시간으로 계정 존재 여부를 알 수 없게 한다
_DUMMY_HASH = hash_password("dummy-password")


def verify_password(password: str, hashed: str) -> bool:
    try:
        # 입력한 비밀번호가 저장된 해시와 맞는지 확인
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode())
    except ValueError:
        return False


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ── 조회 ──
    async def list_users(
        self, keyword: str | None = None, divi: str | None = None, stat: str | None = None,
    ) -> list[User]:
        # select(...): SQL 의 SELECT 문을 파이썬으로 작성. where 로 조건을 이어 붙인다
        stmt = select(User).order_by(User.h_user_idx)
        if keyword:
            # | 는 OR. autoescape 는 검색어의 % _ 를 일반 글자로 취급
            stmt = stmt.where(
                User.h_user_nm.contains(keyword, autoescape=True)
                | User.h_user_id.contains(keyword, autoescape=True))
        if divi:
            stmt = stmt.where(User.h_user_divi == divi)
        if stat:
            stmt = stmt.where(User.h_user_stat == stat)
        return list(await self.db.scalars(stmt))

    async def get(self, h_user_idx: int) -> User:
        # db.get: 기본키(번호)로 1건 조회. 없으면 None
        user = await self.db.get(User, h_user_idx)
        if user is None:
            raise HTTPException(status_code=404, detail=USER_NOT_FOUND)
        return user

    async def get_by_user_id(self, h_user_id: str) -> User | None:
        return await self.db.scalar(select(User).where(User.h_user_id == h_user_id))

    # ── 저장 ──
    async def create(self, payload: UserCreate, regi_id: str | None = None) -> User:
        # model_dump: 입력값을 dict 로 변환 (비밀번호는 제외)
        data = payload.model_dump(exclude={"password"})
        # bcrypt 는 CPU 를 오래 써서 스레드로 넘긴다 (이벤트 루프에서 돌리면 다른 요청이 모두 멈춘다)
        hashed = await asyncio.to_thread(hash_password, payload.password)
        # h_user_dept_cd 는 NOT NULL 이고 항상 h_dept_cd 와 같다
        # **data: dict 의 항목들을 h_user_id=..., h_user_nm=... 처럼 풀어서 넣는다
        user = User(**data, h_user_dept_cd=payload.h_dept_cd, h_pswd=hashed, h_user_regi_id=regi_id)
        # add 는 저장 예약, commit 때 실제 저장, refresh 는 DB 가 채운 값(번호 등) 다시 읽기
        self.db.add(user)
        await commit_or_409(self.db, DUPLICATE_ID)
        await self.db.refresh(user)
        return user

    # ── 수정 (보낸 항목만) ──
    async def update(self, h_user_idx: int, payload: UserUpdate, me_idx: int, updt_id: str) -> User:
        user = await self.get(h_user_idx)
        # exclude_unset: 요청에 실제로 보낸 항목만 담는다
        changes = payload.model_dump(exclude_unset=True)
        if h_user_idx == me_idx:
            self._check_self_change(user, changes)
        # pop: 값을 꺼내면서 changes 에서는 제거 (비밀번호는 해시해서 따로 저장)
        password = changes.pop("password", None)
        self._check_required(changes)
        if "h_dept_cd" in changes and changes["h_dept_cd"] != user.h_dept_cd:
            if user.h_role_idx is not None:
                # 같은 저장(commit)에서 권한 변경 이력도 남긴다
                role_nm = await self.db.scalar(select(Role.h_role_nm).where(Role.h_role_idx == user.h_role_idx))
                self.db.add(PermLog(
                    h_log_type="USER_REMOVE", h_role_idx=user.h_role_idx, h_role_nm=role_nm,
                    h_target_id=user.h_user_id, h_target_nm=user.h_user_nm,
                    h_before=role_nm or NO_ROLE, h_after=NO_ROLE, h_log_regi_id=updt_id))
            user.h_role_idx = None                       # 부서를 옮기면 이전 업무의 그룹은 해제
            user.h_user_dept_cd = changes["h_dept_cd"]   # 두 부서 컬럼은 항상 같은 값
        # setattr(user, "h_user_nm", 값) 은 user.h_user_nm = 값 과 같다
        for key, value in changes.items():
            setattr(user, key, value)
        if password:
            user.h_pswd = await asyncio.to_thread(hash_password, password)
        if self.db.is_modified(user):     # 실제로 바뀐 값이 있을 때만 수정자를 남긴다
            user.h_user_updt_id = updt_id
        await commit_or_409(self.db, DUPLICATE_ID)
        await self.db.refresh(user)
        return user

    # @staticmethod: self(객체 상태)를 쓰지 않는 함수
    # 본인의 부서·팀장·상태를 바꾸면 스스로 권한·로그인을 잃을 수 있어 막는다
    @staticmethod
    def _check_self_change(user: User, changes: dict) -> None:
        for key in SELF_LOCKED_FIELDS:
            if key in changes and changes[key] != getattr(user, key):
                raise HTTPException(status_code=400, detail="본인 계정의 부서·팀장·상태는 바꿀 수 없어요.")

    @staticmethod
    def _check_required(changes: dict) -> None:
        for key in REQUIRED_FIELDS:
            if key in changes and changes[key] is None:
                raise HTTPException(status_code=422, detail=f"{key} 는 비울 수 없어요.")

    # ── 삭제 ──
    async def delete(self, h_user_idx: int, me_idx: int) -> None:
        if h_user_idx == me_idx:
            raise HTTPException(status_code=400, detail="본인 계정은 삭제할 수 없어요.")
        user = await self.get(h_user_idx)
        await self.db.delete(user)
        await commit_or_409(self.db, INVALID_REQUEST)

    # ── 로그인 ──
    async def login(self, payload: LoginRequest) -> User:
        user = await self.get_by_user_id(payload.h_user_id)
        # 아이디가 없든 비밀번호가 틀리든 같은 메시지 (계정 존재 여부를 알려주지 않기 위해)
        ok = await asyncio.to_thread(verify_password, payload.password, user.h_pswd if user else _DUMMY_HASH)
        if user is None or not ok:
            raise HTTPException(status_code=401, detail="아이디 또는 비밀번호가 올바르지 않아요.")
        if user.h_user_stat == RETIRED:
            raise HTTPException(status_code=403, detail="로그인할 수 없는 계정이에요.")
        # 비밀번호가 맞은 뒤에 비교한다. 비밀번호를 모르면 계정이 어느 유형인지 알 수 없다
        if user.h_user_type != payload.login_type:
            raise HTTPException(status_code=403, detail="선택한 로그인 구분과 계정 유형이 달라요.")
        return user

    # 세션의 직원 번호 → 직원. 세션이 없거나, 직원이 없거나, 퇴직이면 None
    async def user_from_session(self, h_user_idx: int | None) -> User | None:
        if h_user_idx is None:
            return None
        user = await self.db.get(User, h_user_idx)
        if user is None or user.h_user_stat == RETIRED:
            return None
        return user


def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(db)
