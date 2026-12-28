# 어느 모듈에서나 쓰는 챗봇 도구
from sqlalchemy.ext.asyncio import AsyncSession

from models.HRM.hrm_user_models import User
from services.CHATBOT.tool_base import NoInput, Tool
from services.HRM.hrm_perm_service import PermService


async def _my_menus(user: User, db: AsyncSession, args: NoInput):
    return await PermService(db).menu_tree(user)


COMMON_TOOLS: dict[str, Tool] = {
    "my_menus": Tool(
        label="내 메뉴",
        description="내가 쓸 수 있는 메뉴와 기능을 조회한다.",
        input_model=NoInput, need=None, run=_my_menus),
}
