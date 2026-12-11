# 권한(메뉴/권한 묶음) API 요청/응답 형식

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

# 작업 5가지: 조회 / 등록 / 변경 / 삭제 / 처리
Func = Literal["VIEW", "CREATE", "UPDATE", "DELETE", "PROCESS"]
# 업무 코드: 1 시스템 / 2 재무 / 3 영업 / 4 재고 / 5 회계 / 6 협력사
BizCd = Annotated[int, Field(ge=1, le=6)]
# 묶음 이름: 앞뒤 공백을 지운 뒤 1~50자
RoleNm = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


# 왼쪽 메뉴 한 칸. children 안에 하위 메뉴가 같은 모양으로 들어간다
class MenuNode(BaseModel):
    h_menu_cd: int
    h_menu_nm: str
    funcs: list[str]               # 내가 쓸 수 있는 기능 (대분류는 빈 목록)
    children: list["MenuNode"]


# 묶음 만들기 / 이름 바꾸기
class RoleNameIn(BaseModel):
    h_role_nm: RoleNm


# 묶음의 권한 저장. 보낸 내용으로 통째로 바뀐다
class RolePermsIn(BaseModel):
    perms: dict[BizCd, list[Func]]     # {업무코드: ["VIEW", "CREATE", ...]}


# 묶음 응답
class RoleOut(BaseModel):
    h_role_idx: int
    h_role_nm: str
    perms: dict[int, list[str]]        # {업무코드: [작업 이름]}. 권한이 없는 업무는 빠진다
    user_count: int                    # 이 묶음을 가진 직원 수


# 묶음에 추가/삭제할 직원 번호 목록
class RoleUsersIn(BaseModel):
    user_ids: list[int] = Field(min_length=1)


class RoleUsersOut(BaseModel):
    changed: int                       # 실제로 추가/삭제된 직원 수
    moved: int = 0                     # 그중 다른 묶음에서 옮겨 온 직원 수
