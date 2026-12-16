# 챗봇 질문 처리: 질문 검사 → (AI 호출 자리) → 답변 검사
from sqlalchemy.ext.asyncio import AsyncSession

from models.HRM.hrm_user_models import User
from services.CHATBOT.ai_guard import check_question, clean_answer
from services.CHATBOT.ai_tools import allowed_tools

NOT_CONNECTED = "아직 AI 가 연결되지 않아 답변할 수 없어요."


# 돌려주는 값은 ChatOut 모양
async def ask(user: User, db: AsyncSession, module: str, question: str) -> dict:
    check_question(user, question)
    tools = await allowed_tools(user, db, module)
    # AI 를 연결할 때: 여기서 SYSTEM_RULES, tools_for(), run_tool() 로 모델을 호출해 답변을 만든다
    return {"answer": clean_answer(NOT_CONNECTED), "tools": [tool.label for tool in tools.values()]}
