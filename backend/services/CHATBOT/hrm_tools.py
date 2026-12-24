# HRM(인사/권한) 화면에서 쓰는 챗봇 도구
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.HRM.hrm_user_models import User
from services.CHATBOT.tool_base import NoInput, Tool
from services.HRM.hrm_perm_service import PERM_USERS
from services.HRM.hrm_role_service import RoleService
from services.HRM.hrm_user_service import RETIRED

MAX_ROWS = 20


class SearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    keyword: str = Field(min_length=1, max_length=30, description="직원 이름의 일부")


# 직원 검색은 직원 목록 API 처럼 로그인한 직원 모두 가능하지만, 로그인 아이디와 비밀번호는 내보내지 않는다
async def _search_users(user: User, db: AsyncSession, args: SearchInput):
    stmt = (select(User.h_user_nm, User.h_dept_cd, User.h_user_lead_yn)
            .where(User.h_user_nm.contains(args.keyword, autoescape=True),
                   User.h_user_stat.is_distinct_from(RETIRED))
            .order_by(User.h_user_idx).limit(MAX_ROWS))
    return [{"name": name, "dept_cd": dept, "lead": lead} for name, dept, lead in await db.execute(stmt)]


async def _list_roles(user: User, db: AsyncSession, args: NoInput):
    return await RoleService(db).list_roles()


HRM_TOOLS: dict[str, Tool] = {
    "search_users": Tool(
        label="직원 검색",
        description="재직 중인 직원을 이름으로 찾는다. 부서코드(10 영업, 20 구매, 30 재무, 40 관리, 90 전산)와 팀장 여부를 준다.",
        input_model=SearchInput, need=None, run=_search_users),
    "list_roles": Tool(
        label="권한 그룹 목록",
        description="권한 그룹 목록과 각 그룹의 권한, 인원을 조회한다.",
        input_model=NoInput, need=(PERM_USERS, "VIEW"), run=_list_roles),
}
