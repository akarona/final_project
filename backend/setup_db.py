# 새 PC 에서 한 번 실행하는 DB 준비 스크립트. backend 폴더에서 `python setup_db.py`
# 데이터베이스 → 테이블 → 기본 메뉴(인사/권한) 순서로 없는 것만 만든다. 이미 있는 데이터는 고치거나 지우지 않는다.

import asyncio

import pymysql

from config.database import AsyncSessionLocal, Base, engine
from config.settings import settings
from models.HRM.hrm_user_models import Menu

# (메뉴 코드, 이름, 상위 메뉴, 순서). 상위 메뉴가 하위 메뉴보다 먼저 와야 한다
DEFAULT_MENUS = [
    (4000, "인사/권한 관리 (HRM)", None, 5),
    (4002, "사용자추가", 4000, 1),
    (9001, "업무권한관리", 4000, 2),
    (9002, "업무권한사용자관리", 4000, 3),
]


def create_database() -> None:
    # 데이터베이스가 아직 없을 수 있으므로 DB 이름 없이 접속한다
    conn = pymysql.connect(
        host=settings.db_host,
        port=int(settings.db_port),
        user=settings.db_user,
        password=settings.db_pwd,
        charset="utf8mb4",
    )
    try:
        name = settings.db_name.replace("`", "``")
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
    finally:
        conn.close()


async def create_tables_and_menus() -> int:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    added = 0
    async with AsyncSessionLocal() as session:
        for code, name, parent, sort_no in DEFAULT_MENUS:
            if await session.get(Menu, code) is None:
                session.add(Menu(h_menu_cd=code, h_menu_nm=name, h_up_menu_cd=parent, h_sort_no=sort_no))
                await session.flush()
                added += 1
        await session.commit()

    await engine.dispose()
    return added


if __name__ == "__main__":
    create_database()
    count = asyncio.run(create_tables_and_menus())
    print(f"DB 준비 완료: {settings.db_name} (새로 추가한 메뉴 {count}개)")
