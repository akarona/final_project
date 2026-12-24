# 로그인·권한 확인을 모아 둔 파일
#  1) 다른 API 파일이 쓰는 검사 함수: get_current_user(로그인) / require_admin(전산팀장) / require_perm(메뉴 권한)
#  2) 로그인 API: 로그인 / 로그아웃 / 내 정보
# 세션은 서버 메모리에 두고, 세션 ID 만 HttpOnly 쿠키(dash-session)로 주고받는다.
# Depends(...): FastAPI 가 필요한 객체를 알아서 만들어 넣어준다

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from config.settings import settings
from models.HRM.hrm_user_models import User
from schemas.HRM.hrm_user_schemas import LoginRequest, UserMe
from services.HRM.hrm_comm_service import CHIEF_DEPT, is_chief
from services.HRM.hrm_login_guard import check_login_attempt, login_succeeded  # , is_local_request
from services.HRM.hrm_perm_service import PermService, get_perm_service
from services.HRM.hrm_session import DEFAULT_LOGIN_TYPE, create_session, delete_session, read_login_type, read_session
from services.HRM.hrm_user_service import UserService, get_user_service

# APIRouter: 관련 API 그룹. prefix 때문에 아래 주소는 모두 /auth 로 시작한다
auth_router = APIRouter(prefix="/auth", tags=["로그인"])

SESSION_COOKIE = "dash-session"   # 프론트 proxy.ts 와 같은 이름
SESSION_TTL = 60 * 60             # 기본: 60분 (브라우저를 닫으면 쿠키 삭제)
REMEMBER_TTL = 60 * 60 * 24 * 7   # 로그인 유지: 7일


# 요청의 쿠키에 담긴 세션 ID (없으면 None)
def _session_id(request: Request) -> str | None:
    return request.cookies.get(SESSION_COOKIE)


# ── 검사 함수 ──
# 개발용(SKIP_LOGIN) 가상의 전산팀장. DB에 저장하지 않는다
def _dev_user() -> User:
    return User(h_user_idx=0, h_user_id="dev", h_user_nm="개발용 계정",
                h_dept_cd=CHIEF_DEPT, h_user_dept_cd=CHIEF_DEPT, h_user_lead_yn="Y")


# 로그인한 직원 확인 (인증이 필요한 API에서 Depends 로 쓴다). 쿠키의 세션 ID → 서버 세션 → 직원 조회
async def get_current_user(request: Request, service: UserService = Depends(get_user_service)) -> User:
    user = await service.user_from_session(read_session(_session_id(request)))
    # 개발용: SKIP_LOGIN=true 면 로그인하지 않아도 통과
    # [꺼 둠] 이 PC 에서 온 요청만 통과시키는 제한. 지금은 SKIP_LOGIN 을 켜면 다른 PC 의 요청도 전산팀장이 된다
    # 다시 켜려면: 아래 주석 줄로 바꾸고, hrm_login_guard.py 의 주석과 위쪽 import 를 풀고,
    #             frontend/package.json 의 dev 를 "next dev -H 127.0.0.1" 로 바꾼다
    # if user is None and settings.skip_login and is_local_request(request):
    if user is None and settings.skip_login:
        user = _dev_user()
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


# ── 로그인 API ──
def _is_https(request: Request) -> bool:
    # x-forwarded-proto: 중간 서버(프록시)를 거쳤을 때 원래 접속이 https 였는지 알려주는 값
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"


def _set_session_cookie(request: Request, response: Response, sid: str, max_age: int | None) -> None:
    # max_age=None 이면 브라우저를 닫을 때 삭제되는 쿠키
    # httponly: 자바스크립트가 쿠키를 못 읽음 / samesite: 다른 사이트발 요청에 쿠키 제한 / secure: https 에서만 전송
    response.set_cookie(SESSION_COOKIE, sid, max_age=max_age, httponly=True, samesite="lax", secure=_is_https(request), path="/")


# 로그인: 성공하면 세션 쿠키 설정
# 204 = 성공했지만 돌려줄 내용은 없음
@auth_router.post("/login", status_code=204)
async def login(
    payload: LoginRequest, request: Request, response: Response,
    service: UserService = Depends(get_user_service),
):
    check_login_attempt(payload.h_user_id)
    user = await service.login(payload)
    login_succeeded(payload.h_user_id)
    ttl = REMEMBER_TTL if payload.remember else SESSION_TTL
    delete_session(_session_id(request))      # 다시 로그인하면 이전 세션은 버린다
    sid = create_session(user.h_user_idx, ttl, payload.login_type)
    _set_session_cookie(request, response, sid, ttl if payload.remember else None)


@auth_router.post("/logout", status_code=204)
async def logout(request: Request, response: Response):
    delete_session(_session_id(request))      # 서버에서 지워야 복사해 둔 쿠키도 못 쓴다
    response.delete_cookie(SESSION_COOKIE, path="/")


# 로그인한 직원 정보
@auth_router.get("/me", response_model=UserMe)
async def me(request: Request, user: User = Depends(get_current_user)):
    # DB 객체에서 같은 이름의 항목을 옮겨 담고, is_admin·login_type 만 채운다 (SKIP_LOGIN 처럼 세션이 없으면 직원)
    login_type = read_login_type(_session_id(request)) or DEFAULT_LOGIN_TYPE
    return UserMe.model_validate(user).model_copy(update={"is_admin": is_chief(user), "login_type": login_type})
