# hrm_user / hrm_role / hrm_role_perm / hrm_menu 는 DB 에 직접 만들어 둔 테이블이며, 이 모델은 그 실제 컬럼에 맞춘 것이다.
# 코드값: 부서(h_dept_cd) 10 영업 / 20 구매 / 30 재무 / 40 관리 / 90 전산, 기능(h_perm_func_cd) 10 접근 / 20 조회 / 30 등록 / 40 수정
# 메뉴 이름·계층·담당 부서·사용 여부는 모두 hrm_menu 에서 읽는다.

from datetime import datetime

from sqlalchemy import DateTime, ForeignKeyConstraint, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from config.database import Base


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# 클래스 1개 = DB 테이블 1개, 아래 속성 1개 = 컬럼 1개
class User(Base):
    __tablename__ = "hrm_user"
    # 묶음은 (번호, 부서) 쌍으로 연결된다. 그래서 직원의 부서와 묶음의 부서가 DB 에서도 같아야 한다
    __table_args__ = (
        ForeignKeyConstraint(["h_role_idx", "h_role_dept_cd"], ["hrm_role.h_role_idx", "hrm_role.h_role_dept_cd"]),
    )

    # primary_key: 행을 구분하는 고유 번호 / autoincrement: 번호 자동 증가
    h_user_idx: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # unique: 중복 불가 / index: 검색을 빠르게
    h_user_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    h_user_nm: Mapped[str] = mapped_column(String(30))
    h_pswd: Mapped[str] = mapped_column(String(200))
    # nullable=True: 비워둘 수 있는 컬럼
    h_user_divi: Mapped[str | None] = mapped_column(String(100), nullable=True)   # 표시용 구분(직책 등)
    h_user_stat: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # default: 값을 안 주면 저장할 때 이 함수의 결과(현재 시각)를 넣는다
    h_regi_dt: Mapped[str | None] = mapped_column(String(50), default=_now_str)
    h_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # 권한: 부서 코드, 배정된 묶음(없으면 NULL), 팀장급 여부('Y'/'N')
    # h_role_dept_cd 는 NOT NULL 이며 항상 h_dept_cd 와 같은 값을 넣는다. (h_lead_yn 은 h_user_lead_yn 과 중복이라 쓰지 않는다)
    h_dept_cd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    h_role_dept_cd: Mapped[int] = mapped_column(Integer)
    h_role_idx: Mapped[int | None] = mapped_column(Integer, nullable=True)
    h_user_lead_yn: Mapped[str] = mapped_column(String(1), default="N", server_default="N")


# 부서별 권한 묶음. 직원 한 명에 묶음 하나
class Role(Base):
    __tablename__ = "hrm_role"
    # 같은 부서 안에서는 묶음 이름이 겹칠 수 없다. (번호, 부서) 쌍은 다른 테이블이 참조하는 대상
    __table_args__ = (
        UniqueConstraint("h_role_dept_cd", "h_role_nm"),
        UniqueConstraint("h_role_idx", "h_role_dept_cd"),
    )

    h_role_idx: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    h_role_dept_cd: Mapped[int] = mapped_column(Integer)
    h_role_nm: Mapped[str] = mapped_column(String(50))
    # server_default: DB 가 직접 현재 시각을 채운다
    h_role_regi_dt: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    h_role_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)


# 묶음 × 메뉴 × 기능 한 칸이 한 줄. 삭제 기능은 없고, 권한 관리 메뉴(9001~9003)는 DB CHECK 로 저장이 막혀 있다
class RolePermission(Base):
    __tablename__ = "hrm_role_perm"
    # 부서 컬럼 하나로 묶음의 부서와 메뉴의 부서를 둘 다 검사한다
    __table_args__ = (
        ForeignKeyConstraint(["h_role_idx", "h_role_dept_cd"], ["hrm_role.h_role_idx", "hrm_role.h_role_dept_cd"]),
        ForeignKeyConstraint(["h_menu_cd", "h_role_dept_cd"], ["hrm_menu.h_menu_cd", "hrm_menu.h_menu_dept_cd"]),
    )

    # primary_key 가 3개: 세 값의 조합이 한 행을 구분한다 (복합키)
    h_role_idx: Mapped[int] = mapped_column(Integer, primary_key=True)
    h_menu_cd: Mapped[int] = mapped_column(Integer, primary_key=True)    # 4자리 (hrm_menu.h_menu_cd)
    h_role_dept_cd: Mapped[int] = mapped_column(Integer)                 # 묶음의 부서 = 메뉴의 담당 부서여야 함
    # with_variant: MySQL 에서는 TINYINT(작은 정수) 타입을 쓴다
    h_perm_func_cd: Mapped[int] = mapped_column(Integer().with_variant(TINYINT(unsigned=True), "mysql"), primary_key=True)
    h_perm_regi_dt: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    h_perm_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)


# 메뉴 한 개가 한 줄. 대분류(1000 등) 아래에 하위 메뉴가 달린다
class Menu(Base):
    __tablename__ = "hrm_menu"
    __table_args__ = (
        UniqueConstraint("h_menu_cd", "h_menu_dept_cd"),
        # 같은 테이블을 참조: 상위 메뉴도 hrm_menu 의 한 줄이다
        ForeignKeyConstraint(["h_up_menu_cd"], ["hrm_menu.h_menu_cd"]),
    )

    h_menu_cd: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)  # 번호를 직접 정한다
    h_menu_nm: Mapped[str] = mapped_column(String(50))
    h_up_menu_cd: Mapped[int | None] = mapped_column(Integer, nullable=True)      # 대분류는 NULL
    h_menu_dept_cd: Mapped[int | None] = mapped_column(Integer, nullable=True)    # 대분류·권한 관리 메뉴는 NULL
    h_sort_no: Mapped[int] = mapped_column(Integer)                               # 같은 상위 메뉴 안에서의 순서
    h_menu_use_yn: Mapped[str] = mapped_column(String(1), default="Y", server_default="Y")
    h_regi_dt: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())
    h_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
