# 직원(hrm_user) API 요청/응답 형식. 필드 이름은 models/HRM/hrm_user_models.py 의 User 와 같다.

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# 부서 코드: 10 영업 / 20 구매 / 30 재무 / 40 관리 / 90 전산
# Literal: 적힌 값 중 하나만 허용
Dept = Literal[10, 20, 30, 40, 90]
Lead = Literal["Y", "N"]


# bcrypt 는 비밀번호를 72바이트까지만 쓴다 (한글은 글자당 3바이트)
def _check_password(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("비밀번호가 너무 길어요. (영문 72자, 한글 24자 이내)")
    return value


# 직원 저장
# BaseModel: 들어온 데이터의 타입·길이를 자동으로 검사한다 (틀리면 422 오류)
class UserCreate(BaseModel):
    h_user_id: str = Field(min_length=1, max_length=100)    # 로그인 아이디
    h_user_nm: str = Field(min_length=1, max_length=30)     # 이름
    password: str = Field(min_length=4)                     # 평문 비밀번호 (저장할 때 해시로 바꿈)
    h_dept_cd: Dept                                         # 부서 코드 (필수)
    h_user_lead_yn: Lead = "N"                              # 팀장급 여부
    h_user_divi: str | None = Field(default=None, max_length=100)  # 표시용 구분/직책
    h_user_stat: str | None = Field(default="재직", max_length=50)  # 상태

    # password 값이 들어올 때 _check_password 도 실행해서 검사
    _pw = field_validator("password")(_check_password)


# 직원 수정: 보낸 항목만 바꾼다
class UserUpdate(BaseModel):
    h_user_id: str | None = Field(default=None, min_length=1, max_length=100)
    h_user_nm: str | None = Field(default=None, min_length=1, max_length=30)
    password: str | None = Field(default=None, min_length=4)
    h_dept_cd: Dept | None = None
    h_user_lead_yn: Lead | None = None
    h_user_divi: str | None = Field(default=None, max_length=100)
    h_user_stat: str | None = Field(default=None, max_length=50)

    @field_validator("password")
    @classmethod
    def _pw(cls, value: str | None) -> str | None:
        return value if value is None else _check_password(value)


# 직원 응답 (비밀번호 h_pswd 는 절대 내보내지 않는다)
class UserOut(BaseModel):
    # from_attributes: DB 객체(User)를 그대로 이 응답 형식으로 바꿀 수 있게
    model_config = ConfigDict(from_attributes=True)

    h_user_idx: int
    h_user_id: str
    h_user_nm: str
    h_user_divi: str | None = None
    h_user_stat: str | None = None
    h_dept_cd: int | None = None
    h_user_lead_yn: str = "N"
    h_role_idx: int | None = None
    h_regi_dt: str | None = None
    h_regi_id: str | None = None


class LoginRequest(BaseModel):
    h_user_id: str
    password: str
    remember: bool = False


class UserMe(BaseModel):
    h_user_idx: int
    h_user_id: str
    h_user_nm: str
    h_user_divi: str | None = None
    is_admin: bool = False      # 전산팀장 여부 (직원 등록/수정/삭제 권한)


# ── 메뉴 권한 ──
# 업무 기능은 4가지뿐 (삭제 없음). Literal 이라 DELETE 등은 422 로 거부된다
Func = Literal["ACCESS", "VIEW", "CREATE", "UPDATE"]


# 왼쪽 메뉴 한 칸. children 안에 하위 메뉴가 같은 모양으로 들어간다
class MenuNode(BaseModel):
    h_menu_cd: int
    h_menu_nm: str
    funcs: list[str]               # 내가 쓸 수 있는 기능 (대분류는 빈 목록)
    children: list["MenuNode"]


class RoleCreate(BaseModel):
    h_role_dept_cd: Dept
    h_role_nm: str = Field(min_length=1, max_length=50)


class RolePermsIn(BaseModel):
    perms: dict[int, list[Func]]     # {메뉴코드(4자리): ["ACCESS", "VIEW", ...]}


class AssignRole(BaseModel):
    h_role_idx: int | None = None    # None 이면 배정 해제
