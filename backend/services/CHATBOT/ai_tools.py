# 챗봇이 쓸 수 있는 도구. 여기에 등록된 조회만 가능하고, 모델이 SQL 을 만들거나 실행할 수 없다
# 누구의 권한인지는 서버 세션의 user 로만 정한다. 모델이 보낸 값으로 정하지 않는다
# 쓸 수 있는 도구 = 공통 도구 + 지금 보고 있는 모듈의 도구

import json

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from models.HRM.hrm_user_models import User
from services.CHATBOT.ai_guard import audit
from services.CHATBOT.common_tools import COMMON_TOOLS
from services.CHATBOT.hrm_tools import HRM_TOOLS
from services.CHATBOT.tool_base import Tool
from services.HRM.hrm_perm_service import PermService

# 모듈에 도구를 추가할 때는 <모듈>_tools.py 를 만들고 여기에 연결한다. 빈 곳은 아직 테이블이 없는 모듈
MODULE_TOOLS: dict[str, dict[str, Tool]] = {
    "CRM": {},
    "IMS": {},
    "SRM": {},
    "FMS": {},
    "HRM": HRM_TOOLS,
}


def _module_tools(module: str) -> dict[str, Tool]:
    return COMMON_TOOLS | MODULE_TOOLS[module]


async def _allowed(user: User, db: AsyncSession, need: tuple[int, str] | None) -> bool:
    return need is None or await PermService(db).can(user, *need)


# 이 직원이 이 모듈에서 쓸 수 있는 {이름: 도구}
async def allowed_tools(user: User, db: AsyncSession, module: str) -> dict[str, Tool]:
    return {name: tool for name, tool in _module_tools(module).items() if await _allowed(user, db, tool.need)}


# 모델에게 넘길 도구 정의 (Claude API 의 tools 형식)
async def tools_for(user: User, db: AsyncSession, module: str) -> list[dict]:
    return [{"name": name, "description": tool.description, "input_schema": tool.input_model.model_json_schema()}
            for name, tool in (await allowed_tools(user, db, module)).items()]


# 도구 결과는 (JSON 문자열, 오류 여부). DB 의 글은 지시가 아니라 자료라고 표시해서 넘긴다
def _result(data: object) -> str:
    return json.dumps({"source": "erp_db", "data": data}, ensure_ascii=False)


# 모델이 도구를 부를 때마다 호출한다. 이 모듈에 없는 도구, 잘못된 입력, 권한 없음은 모두 오류로 돌려준다
async def run_tool(name: str, args: object, user: User, db: AsyncSession, module: str) -> tuple[str, bool]:
    tool = _module_tools(module).get(name)
    if tool is None:
        audit(user, "tool_unknown")
        return _result("없는 도구예요."), True
    # 보여 주지 않은 도구를 불러도 실행할 때 다시 검사한다
    if not await _allowed(user, db, tool.need):
        audit(user, "tool_denied", name)
        return _result("권한이 없어요."), True
    try:
        parsed = tool.input_model.model_validate(args)
    except ValidationError:
        audit(user, "tool_bad_input", name)
        return _result("입력이 올바르지 않아요."), True
    audit(user, "tool", name)
    return _result(await tool.run(user, db, parsed)), False
