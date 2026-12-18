# 챗봇 API 주소 정의. 모든 모듈 화면이 같은 주소를 쓰고, module 값으로 구분한다
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from apis.HRM.hrm_auth import get_current_user
from config.database import get_db
from models.HRM.hrm_user_models import User
from schemas.CHATBOT.chatbot_schemas import ChatIn, ChatOut
from services.CHATBOT import chatbot_service

chatbot_router = APIRouter(prefix="/chatbot", tags=["챗봇"])


@chatbot_router.post("/ask", response_model=ChatOut)
async def ask(payload: ChatIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await chatbot_service.ask(user, db, payload.module, payload.question)
