# 챗봇 API 요청/응답 형식
from typing import Literal

from pydantic import BaseModel

# 질문한 화면이 속한 모듈
Module = Literal["CRM", "IMS", "SRM", "FMS", "HRM"]


class ChatIn(BaseModel):
    module: Module
    question: str          # 길이 검사는 services/CHATBOT/ai_guard.py 에서 한다


class ChatOut(BaseModel):
    answer: str
    tools: list[str]       # 이 모듈에서 내가 쓸 수 있는 조회 항목
