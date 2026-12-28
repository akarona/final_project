# 직원(hrm_user) API 주소 정의: 직원 저장/조회/수정/삭제
# 조회는 로그인한 직원 모두, 등록/수정/삭제는 전산팀장만 가능하다.

from fastapi import APIRouter, Depends

from apis.HRM.hrm_auth import get_current_user, require_admin
from models.HRM.hrm_user_models import User
from schemas.HRM.hrm_user_schemas import UserCreate, UserOut, UserUpdate
from services.HRM.hrm_user_service import UserService, get_user_service

# dependencies: 이 라우터의 모든 API 는 실행 전에 로그인부터 확인한다
user_router = APIRouter(prefix="/hrm/user", tags=["직원"], dependencies=[Depends(get_current_user)])


# 직원 목록 (이름/아이디 검색, 구분·상태 필터)
# response_model: 응답에는 UserOut 에 정의한 항목만 나간다
@user_router.get("", response_model=list[UserOut])
async def list_users(
    keyword: str | None = None, divi: str | None = None, stat: str | None = None,
    service: UserService = Depends(get_user_service),
):
    return await service.list_users(keyword, divi, stat)


# 직원 1명 조회
# 주소의 {h_user_idx} 값이 같은 이름의 매개변수로 들어온다
@user_router.get("/{h_user_idx}", response_model=UserOut)
async def get_user(h_user_idx: int, service: UserService = Depends(get_user_service)):
    return await service.get(h_user_idx)


# 직원 저장(등록): 등록자(h_user_regi_id)는 로그인한 직원으로 기록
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
    return await service.update(h_user_idx, payload, me.h_user_idx, updt_id=me.h_user_id)


# 직원 삭제 (본인 계정은 삭제 불가)
@user_router.delete("/{h_user_idx}", status_code=204)
async def delete_user(
    h_user_idx: int, me: User = Depends(require_admin),
    service: UserService = Depends(get_user_service),
):
    await service.delete(h_user_idx, me.h_user_idx)
