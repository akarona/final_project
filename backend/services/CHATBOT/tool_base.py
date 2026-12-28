# 챗봇 도구의 공통 형식. 모듈별 도구 파일(*_tools.py)이 같이 쓴다
from collections.abc import Awaitable, Callable
from typing import NamedTuple

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from models.HRM.hrm_user_models import User


class NoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Tool(NamedTuple):
    label: str                              # 화면에 보여 줄 이름
    description: str                        # 모델에게 알려주는 설명
    input_model: type[BaseModel]            # 입력 형식
    need: tuple[int, str] | None            # 필요한 권한 (메뉴코드, 작업). None 이면 로그인만 필요
    run: Callable[[User, AsyncSession, BaseModel], Awaitable[object]]
