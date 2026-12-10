# 로그인 API 주소 정의: 로그인 / 로그아웃 / 내 정보
# 세션은 HttpOnly 쿠키(dash-session)로 주고받는다.

from fastapi import APIRouter, Depends, Request, Response

from apis.HRM.deps import SESSION_COOKIE, get_current_user
from models.HRM.hrm_user_models import User
from schemas.HRM.hrm_user_schemas import LoginRequest, UserMe
from services.HRM.auth_token import make_token
from services.HRM.hrm_common import is_chief
from services.HRM.hrm_user_service import UserService, get_user_service

# APIRouter: 관련 API 묶음. prefix 때문에 아래 주소는 모두 /auth 로 시작한다
router = APIRouter(prefix="/auth", tags=["로그인"])

SESSION_TTL = 60 * 60             # 기본: 60분 (브라우저를 닫으면 쿠키 삭제)
REMEMBER_TTL = 60 * 60 * 24 * 7   # 로그인 유지: 7일


def _is_https(request: Request) -> bool:
    # x-forwarded-proto: 중간 서버(프록시)를 거쳤을 때 원래 접속이 https 였는지 알려주는 값
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"


def _set_cookie(request: Request, response: Response, name: str, token: str, max_age: int | None) -> None:
    # max_age=None 이면 브라우저를 닫을 때 삭제되는 쿠키
    # httponly: 자바스크립트가 쿠키를 못 읽음 / samesite: 다른 사이트발 요청에 쿠키 제한 / secure: https 에서만 전송
    response.set_cookie(name, token, max_age=max_age, httponly=True, samesite="lax", secure=_is_https(request), path="/")


# 로그인: 성공하면 세션 쿠키 설정
# 204 = 성공했지만 돌려줄 내용은 없음
@router.post("/login", status_code=204)
async def login(
    payload: LoginRequest, request: Request, response: Response,
    service: UserService = Depends(get_user_service),
):
    user = await service.login(payload)
    ttl = REMEMBER_TTL if payload.remember else SESSION_TTL
    token = make_token(service.session_payload(user), ttl)
    _set_cookie(request, response, SESSION_COOKIE, token, ttl if payload.remember else None)


@router.post("/logout", status_code=204)
async def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE, path="/")


# 로그인한 직원 정보
@router.get("/me", response_model=UserMe)
async def me(user: User = Depends(get_current_user)):
    return UserMe(
        h_user_idx=user.h_user_idx, h_user_id=user.h_user_id, h_user_nm=user.h_user_nm,
        h_user_divi=user.h_user_divi, is_admin=is_chief(user),
    )
