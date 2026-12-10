# 여러 API 파일이 같이 쓰는 검사 함수: 로그인 확인, 권한 확인
# Depends(...): FastAPI 가 필요한 객체를 알아서 만들어 넣어준다

from fastapi import Depends, HTTPException, Request

from models.HRM.hrm_user_models import User
from services.HRM.auth_token import read_token
from services.HRM.hrm_common import is_chief
from services.HRM.hrm_perm_service import PermService, get_perm_service
from services.HRM.hrm_user_service import UserService, get_user_service

SESSION_COOKIE = "dash-session"   # 프론트 proxy.ts 와 같은 이름


# 로그인한 직원 확인 (인증이 필요한 API에서 Depends 로 쓴다). 쿠키 → 토큰 확인 → 직원 조회
async def get_current_user(request: Request, service: UserService = Depends(get_user_service)) -> User:
    user = await service.user_from_session(read_token(request.cookies.get(SESSION_COOKIE)))
    if user is None:
        # 401 = 로그인 안 됨
        raise HTTPException(status_code=401, detail="로그인이 필요해요.")
    return user


def _forbidden() -> HTTPException:
    # 403 = 로그인은 했지만 권한 없음
    return HTTPException(status_code=403, detail="권한이 없어요.")


# 전산팀장만 통과 (직원 등록/수정/삭제용)
async def require_admin(user: User = Depends(get_current_user)) -> User:
    if not is_chief(user):
        raise _forbidden()
    return user


# 업무 API 는 Depends(require_perm(메뉴코드_int, "기능")) 으로 막는다. 예: require_perm(1001, "CREATE")
# 메뉴·기능을 받아 "권한 검사 함수"를 만들어 돌려주는 함수
def require_perm(menu_cd: int, func: str):
    async def check(user: User = Depends(get_current_user), perm: PermService = Depends(get_perm_service)) -> User:
        if not await perm.can(user, menu_cd, func):
            raise _forbidden()
        return user
    return check
