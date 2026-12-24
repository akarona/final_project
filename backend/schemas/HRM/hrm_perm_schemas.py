# 권한(메뉴/권한 그룹) API 요청/응답 형식

from typing import Annotated, Literal

from datetime import datetime

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

# 작업 5가지: 조회 / 등록 / 변경 / 삭제 / 처리
Func = Literal["VIEW", "CREATE", "UPDATE", "DELETE", "PROCESS"]
# 업무 코드: 1 시스템 / 2 재무 / 3 영업 / 4 재고 / 5 회계 / 6 협력사
# 서브권한(조회 전용)은 상위 업무 코드 + 10: 11 ~ 16
# JSON 의 키는 글자("13")라서 int 로 바꾼 뒤 검사한다 (Literal 은 바꿔 주지 않는다)
def _biz_cd(value: int) -> int:
    if value not in (1, 2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16):
        raise ValueError("없는 업무 코드예요.")
    return value


BizCd = Annotated[int, AfterValidator(_biz_cd)]
# 그룹 이름: 앞뒤 공백을 지운 뒤 1~50자
RoleNm = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


# 왼쪽 메뉴 한 칸. children 안에 하위 메뉴가 같은 모양으로 들어간다
class MenuNode(BaseModel):
    h_menu_cd: int
    h_menu_nm: str
    funcs: list[str]               # 내가 쓸 수 있는 기능 (대분류는 빈 목록)
    children: list["MenuNode"]


# 그룹 만들기 / 이름 바꾸기
class RoleNameIn(BaseModel):
    h_role_nm: RoleNm


# 그룹의 권한 저장. 보낸 내용으로 통째로 바뀐다
class RolePermsIn(BaseModel):
    perms: dict[BizCd, list[Func]]     # {업무코드: ["VIEW", "CREATE", ...]}


# 그룹 응답
class RoleOut(BaseModel):
    h_role_idx: int
    h_role_nm: str
    perms: dict[int, list[str]]        # {업무코드: [작업 이름]}. 권한이 없는 업무는 빠진다
    user_count: int                    # 이 그룹을 가진 직원 수


# 그룹에 추가/삭제할 직원 번호 목록
class RoleUsersIn(BaseModel):
    user_ids: list[int] = Field(min_length=1)


class RoleUsersOut(BaseModel):
    changed: int                       # 실제로 추가/삭제된 직원 수
    moved: int = 0                     # 그중 다른 그룹에서 옮겨 온 직원 수


# 앞뒤 공백을 지운 뒤 길이를 제한하는 글. 빈 칸으로 보내면 서비스에서 None 으로 취급한다
def _text(max_length: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, max_length=max_length)]


# 권한 변경 이력 수동 입력 (POST /hrm/perm/log). 바뀐 내용(h_after)은 꼭 적는다
class PermLogIn(BaseModel):
    h_role_nm: _text(50) = ""          # 권한 그룹 이름 (있는 그룹이어야 한다)
    h_target_id: _text(100) = ""       # 대상 직원 아이디 (있는 직원이어야 하며 DB 의 이름을 같이 적는다)
    h_before: _text(2000) = ""
    h_after: _text(50) = Field(min_length=1)   # 변경 후 그룹 이름. h_role_nm 과 같을 수 없다


# 권한 변경 이력 한 줄 (GET /hrm/perm/log)
class PermLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    h_log_idx: int
    h_log_type: str                    # ROLE_CREATE / ROLE_RENAME / ROLE_PERMS / ROLE_DELETE / USER_ADD / USER_REMOVE / MANUAL(수동 입력)
    h_role_idx: int | None
    h_role_nm: str | None
    h_target_id: str | None            # 직원 추가/삭제일 때 대상 직원
    h_target_nm: str | None
    h_before: str | None
    h_after: str | None
    h_log_regi_dt: datetime
    h_log_regi_id: str | None          # 바꾼 직원
