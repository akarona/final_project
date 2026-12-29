# IMS 화면 미리보기 서버. MySQL 과 로그인 없이 실제 IMS API 와 화면을 확인할 때 쓴다 (개발용. 배포에 쓰지 않는다)
# 메모리 DB(SQLite)에 샘플을 넣고 시작하므로, 서버를 끄면 등록·수정한 내용은 사라진다
# 실행 (backend 폴더에서)
#   .venv/Scripts/python tests/IMS/ims_preview.py          IMS 담당자로 보기
#   .venv/Scripts/python tests/IMS/ims_preview.py --view   조회만 가능한 직원으로 보기
# 주소: http://localhost:8010/pages/ims_main.html

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# 메모리 DB 를 쓰므로 실제로 접속하지 않는 가짜 값
os.environ.update(DB_USER="preview", DB_PWD="preview", SKIP_LOGIN="false")
BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from apis.HRM.hrm_auth import get_current_user
from config.database import Base, get_db
from data.IMS.ims_seed import seed
from main import app
from models.HRM.hrm_user_models import Menu, Role, RolePermission, User

VIEW_ONLY = "--view" in sys.argv
engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
Session = async_sessionmaker(engine, expire_on_commit=False)


async def preview_db():
    async with Session() as db:
        yield db


# 로그인한 것으로 치는 가상의 직원
def preview_user() -> User:
    return User(h_user_idx=1, h_user_id="preview", h_user_nm="조회 직원" if VIEW_ONLY else "재고 담당",
                h_dept_cd=20, h_user_dept_cd=20, h_user_lead_yn="N", h_role_idx=1)


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with Session() as db:
        db.add_all([Menu(h_menu_cd=2000, h_menu_nm="재고", h_menu_sort_no=1), Role(h_role_idx=1, h_role_nm="미리보기")])
        await db.flush()
        db.add_all(Menu(h_menu_cd=cd, h_menu_nm=nm, h_up_menu_cd=2000, h_biz_perm_cd=4, h_menu_sort_no=cd)
                   for cd, nm in ((2001, "품목 관리"), (2002, "재고 현황"), (2003, "판매 출고")))
        # 재고 업무(4)의 작업: 20 조회 / 30 등록 / 40 변경
        db.add_all(RolePermission(h_role_idx=1, h_biz_perm_cd=4, h_perm_func_cd=cd) for cd in ((20,) if VIEW_ONLY else (20, 30, 40)))
        await db.commit()
        print("샘플 품목 %d개, 로트 %d개" % await seed(db))
    yield
    await engine.dispose()


app.dependency_overrides[get_db] = preview_db
app.dependency_overrides[get_current_user] = preview_user

# 실제 서비스의 Next.js 처럼 /api/* 는 백엔드로, 나머지는 화면 파일로 보낸다
preview = FastAPI(lifespan=lifespan)
preview.mount("/api", app)
preview.mount("/", StaticFiles(directory=BACKEND.parent / "frontend" / "public"))

if __name__ == "__main__":
    # 127.0.0.1: 이 PC 에서만 접속할 수 있다
    uvicorn.run(preview, host="127.0.0.1", port=8010)
