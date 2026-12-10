# 직원(hrm_user) API 주소 정의: 로그인 + 직원 저장/조회/수정/삭제
# 세션은 HttpOnly 쿠키(dash-session)로 주고받는다.

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from models.HRM.hrm_user_models import User
from schemas.HRM.hrm_user_schemas import (
    AssignRole, LoginRequest, RoleCreate, RolePermsIn, UserCreate, UserMe, UserOut, UserUpdate,
)
from services.HRM.auth_token import make_token, read_token
from services.HRM.hrm_user_service import (
    PERM_SETUP, PermService, UserService, get_perm_service, get_user_service, is_chief,
)

# APIRouter: 관련 API 묶음. prefix 때문에 아래 주소는 모두 /auth 로 시작한다
router = APIRouter(prefix="/auth", tags=["로그인"])

SESSION_COOKIE = "dash-session"   # 프론트 proxy.ts 와 같은 이름
SESSION_TTL = 60 * 60             # 기본: 60분 (브라우저를 닫으면 쿠키 삭제)
REMEMBER_TTL = 60 * 60 * 24 * 7   # 로그인 유지: 7일

# 직원 등록/수정/삭제는 전산팀장(service 의 is_chief)만 가능. 조회는 로그인한 직원 모두 가능


def _is_https(request: Request) -> bool:
    # x-forwarded-proto: 중간 서버(프록시)를 거쳤을 때 원래 접속이 https 였는지 알려주는 값
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"


def _set_cookie(request: Request, response: Response, name: str, token: str, max_age: int | None) -> None:
    # max_age=None 이면 브라우저를 닫을 때 삭제되는 쿠키
    # httponly: 자바스크립트가 쿠키를 못 읽음 / samesite: 다른 사이트발 요청에 쿠키 제한 / secure: https 에서만 전송
    response.set_cookie(name, token, max_age=max_age, httponly=True, samesite="lax", secure=_is_https(request), path="/")


# 로그인한 직원 확인 (인증이 필요한 API에서 Depends 로 쓴다)
async def get_current_user(request: Request, service: UserService = Depends(get_user_service)) -> User:
    # Depends(...): FastAPI 가 필요한 객체를 알아서 만들어 넣어준다. 쿠키 → 토큰 확인 → 직원 조회
    user = await service.user_from_session(read_token(request.cookies.get(SESSION_COOKIE)))
    if user is None:
        # 401 = 로그인 안 됨
        raise HTTPException(status_code=401, detail="로그인이 필요해요.")
    return user


# 전산팀장만 통과 (직원 등록/수정/삭제용)
async def require_admin(user: User = Depends(get_current_user)) -> User:
    if not is_chief(user):
        # 403 = 로그인은 했지만 권한 없음
        raise HTTPException(status_code=403, detail="권한이 없어요.")
    return user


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


# ───────────────────────── 직원 정보 (저장 / 조회 / 수정 / 삭제) ─────────────────────────
# 조회는 로그인만, 등록/수정/삭제는 전산팀장만 가능하다.
# dependencies: 이 라우터의 모든 API 는 실행 전에 로그인부터 확인한다
user_router = APIRouter(prefix="/hrm/user", tags=["직원"], dependencies=[Depends(get_current_user)])


# 직원 목록 (이름/아이디 검색, 구분·상태 필터)
# response_model: 응답에는 UserOut 에 정의한 항목만 나간다
@user_router.get("", response_model=list[UserOut])
async def list_users(
    keyword: str | None = None, divi: str | None = None, stat: str | None = None,
    service: UserService = Depends(get_user_service),
):
    return await service.list(keyword, divi, stat)


# 직원 1명 조회
# 주소의 {h_user_idx} 값이 같은 이름의 매개변수로 들어온다
@user_router.get("/{h_user_idx}", response_model=UserOut)
async def get_user(h_user_idx: int, service: UserService = Depends(get_user_service)):
    return await service.get(h_user_idx)


# 직원 저장(등록): 등록자(h_regi_id)는 로그인한 직원으로 기록
@user_router.post("", response_model=UserOut, status_code=201)
async def create_user(
    payload: UserCreate, me: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    return await service.create(payload, regi_id=me.h_user_id)


# 직원 수정 (보낸 항목만 바뀜. password 를 보내면 비밀번호도 변경. 본인의 부서·팀장·상태는 변경 불가)
@user_router.patch("/{h_user_idx}", response_model=UserOut)
async def update_user(
    h_user_idx: int, payload: UserUpdate, me: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    return await service.update(h_user_idx, payload, me.h_user_idx)


# 직원 삭제 (본인 계정은 삭제 불가)
@user_router.delete("/{h_user_idx}", status_code=204)
async def delete_user(
    h_user_idx: int, me: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    await service.delete(h_user_idx, me.h_user_idx)

# ───────────────────────── 메뉴 권한 (묶음 만들기 / 배정 / 내 메뉴) ─────────────────────────
# 업무 API 는 Depends(require_perm(메뉴코드_int, "기능")) 으로 막는다. 예: require_perm(1001, "CREATE")
# 메뉴·기능을 받아 "권한 검사 함수"를 만들어 돌려주는 함수
def require_perm(menu_cd: int, func: str):
    async def check(user: User = Depends(get_current_user), perm: PermService = Depends(get_perm_service)) -> User:
        if not await perm.can(user, menu_cd, func):
            raise HTTPException(status_code=403, detail="권한이 없어요.")
        return user
    return check


perm_router = APIRouter(prefix="/hrm/perm", tags=["권한"], dependencies=[Depends(get_current_user)])


# 내가 쓸 수 있는 메뉴와 기능 → 프론트 왼쪽 메뉴 구성에 사용
@perm_router.get("/menus", response_model=dict[int, list[str]])
async def my_menus(user: User = Depends(get_current_user), perm: PermService = Depends(get_perm_service)):
    # 기능 집합(set)을 정렬된 목록(list)으로 바꿔서 응답
    return {code: sorted(funcs) for code, funcs in (await perm.my_funcs(user)).items()}


@perm_router.post("/roles", status_code=201)
async def create_role(
    payload: RoleCreate, me: User = Depends(require_perm(PERM_SETUP, "CREATE")),
    perm: PermService = Depends(get_perm_service),
):
    role = await perm.create_role(payload, me.h_user_id)
    return {"h_role_idx": role.h_role_idx, "h_role_dept_cd": role.h_role_dept_cd, "h_role_nm": role.h_role_nm}


@perm_router.get("/roles/{h_role_idx}", response_model=dict[int, list[str]])
async def get_role_perms(
    # 매개변수 이름 _ : 값은 안 쓰고 권한 검사만 하겠다는 뜻
    h_role_idx: int, _: User = Depends(require_perm(PERM_SETUP, "VIEW")),
    perm: PermService = Depends(get_perm_service),
):
    return await perm.role_perms(h_role_idx)


@perm_router.put("/roles/{h_role_idx}", response_model=dict[int, list[str]])
async def set_role_perms(
    h_role_idx: int, payload: RolePermsIn, me: User = Depends(require_perm(PERM_SETUP, "UPDATE")),
    perm: PermService = Depends(get_perm_service),
):
    return await perm.set_role_perms(h_role_idx, payload.perms, me.h_user_id)


@perm_router.delete("/roles/{h_role_idx}", status_code=204)
async def delete_role(
    h_role_idx: int, _: User = Depends(require_perm(PERM_SETUP, "DELETE")),
    perm: PermService = Depends(get_perm_service),
):
    await perm.delete_role(h_role_idx)


# 직원에게 묶음 배정 (h_role_idx=null 이면 해제)
@perm_router.put("/users/{h_user_idx}/role", status_code=204)
async def assign_role(
    h_user_idx: int, payload: AssignRole, me: User = Depends(require_perm(PERM_SETUP, "UPDATE")),
    perm: PermService = Depends(get_perm_service),
):
    await perm.assign_role(h_user_idx, payload.h_role_idx, me.h_user_idx)
