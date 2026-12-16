# hrm_user / hrm_role / hrm_role_perm / hrm_menu 는 DB 에 직접 만들어 둔 테이블이며, 이 모델은 그 실제 컬럼에 맞춘 것이다.
# 코드값: 부서(h_dept_cd) 10 영업 / 20 구매 / 30 재무 / 40 관리 / 90 전산
#         업무(h_biz_perm_cd) 1 시스템 / 2 재무 / 3 영업 / 4 재고 / 5 회계 / 6 협력사
#         작업(h_perm_func_cd) 20 조회 / 30 등록 / 40 변경 / 50 삭제 / 60 처리
# 메뉴 이름·계층·업무 코드·사용 여부는 모두 hrm_menu 에서 읽는다.

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from config.database import Base

# MySQL 에서는 TINYINT(작은 정수) 타입을 쓴다
TinyInt = Integer().with_variant(TINYINT(unsigned=True), "mysql")


# 클래스 1개 = DB 테이블 1개, 아래 속성 1개 = 컬럼 1개
class User(Base):
    __tablename__ = "hrm_user"

    # primary_key: 행을 구분하는 고유 번호 / autoincrement: 번호 자동 증가
    h_user_idx: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # unique: 중복 불가 / index: 검색을 빠르게
    h_user_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    h_user_nm: Mapped[str] = mapped_column(String(30))
    h_pswd: Mapped[str] = mapped_column(String(200))
    # nullable=True: 비워둘 수 있는 컬럼
    h_user_divi: Mapped[str | None] = mapped_column(String(100), nullable=True)   # 표시용 구분(직책 등)
    h_user_stat: Mapped[str | None] = mapped_column(String(50), nullable=True)
    h_user_regi_dt: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())
    h_user_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # 수정일시·수정자: 한 번도 수정하지 않았으면 NULL. onupdate: 행을 고칠 때 현재 시각을 넣는다
    h_user_updt_dt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, onupdate=func.now())
    h_user_updt_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # 권한: 부서 코드, 배정된 묶음(없으면 NULL), 팀장급 여부('Y'/'N')
    # h_user_dept_cd 는 NOT NULL 이며 항상 h_dept_cd 와 같은 값을 넣는다. (h_lead_yn 은 h_user_lead_yn 과 중복이라 쓰지 않는다)
    h_dept_cd: Mapped[int | None] = mapped_column(Integer, nullable=True)
    h_user_dept_cd: Mapped[int] = mapped_column(Integer)
    # ForeignKey: hrm_role 에 있는 번호만 넣을 수 있다
    h_role_idx: Mapped[int | None] = mapped_column(ForeignKey("hrm_role.h_role_idx"), nullable=True)
    h_user_lead_yn: Mapped[str] = mapped_column(String(1), default="N", server_default="N")


# 권한 묶음. 직원 한 명에 묶음 하나. 이름은 겹칠 수 없다
class Role(Base):
    __tablename__ = "hrm_role"

    h_role_idx: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    h_role_nm: Mapped[str] = mapped_column(String(50), unique=True)
    # server_default: DB 가 직접 현재 시각을 채운다
    h_role_regi_dt: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    h_role_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    h_role_updt_dt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, onupdate=func.now())
    h_role_updt_id: Mapped[str | None] = mapped_column(String(100), nullable=True)


# 묶음 × 업무 × 작업. 화면에서 체크한 칸 하나가 한 줄
class RolePermission(Base):
    __tablename__ = "hrm_role_perm"

    # primary_key 가 3개: 세 값의 조합이 한 행을 구분한다 (복합키)
    # ondelete="CASCADE": 묶음을 지우면 DB 가 이 표의 줄도 같이 지운다
    h_role_idx: Mapped[int] = mapped_column(ForeignKey("hrm_role.h_role_idx", ondelete="CASCADE"), primary_key=True)
    h_biz_perm_cd: Mapped[int] = mapped_column(TinyInt, primary_key=True)
    h_perm_func_cd: Mapped[int] = mapped_column(TinyInt, primary_key=True)
    h_perm_regi_dt: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    h_perm_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    h_perm_updt_dt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, onupdate=func.now())
    h_perm_updt_id: Mapped[str | None] = mapped_column(String(100), nullable=True)


# 메뉴 한 개가 한 줄. 대분류(1000 등) 아래에 하위 메뉴가 달린다
class Menu(Base):
    __tablename__ = "hrm_menu"

    h_menu_cd: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)  # 번호를 직접 정한다
    h_menu_nm: Mapped[str] = mapped_column(String(50))
    # 같은 테이블을 참조: 상위 메뉴도 hrm_menu 의 한 줄이다. 대분류는 NULL
    h_up_menu_cd: Mapped[int | None] = mapped_column(ForeignKey("hrm_menu.h_menu_cd"), nullable=True)
    h_biz_perm_cd: Mapped[int | None] = mapped_column(TinyInt, nullable=True)     # 대분류·권한 관리 메뉴는 NULL
    h_menu_sort_no: Mapped[int] = mapped_column(Integer)                               # 같은 상위 메뉴 안에서의 순서
    h_menu_use_yn: Mapped[str] = mapped_column(String(1), default="Y", server_default="Y")
    h_menu_regi_dt: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())
    h_menu_regi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    h_menu_updt_dt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, onupdate=func.now())
    h_menu_updt_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
