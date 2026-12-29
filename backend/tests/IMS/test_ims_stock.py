# IMS 품목·재고 API 테스트. 실제 DB 대신 메모리 DB(SQLite)를 쓰므로 팀 DB 에 영향이 없다
# 실행 (backend 폴더에서): pip install httpx aiosqlite  →  python -m unittest tests/IMS/test_ims_stock.py

import os
import sys
import unittest
from datetime import datetime
from pathlib import Path

# 접속 정보가 없는 PC 에서도 실행되게 가짜 값을 넣는다 (메모리 DB 를 쓰므로 실제로 접속하지 않는다)
os.environ.update(DB_USER="test", DB_PWD="test", SKIP_LOGIN="false")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import httpx
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from apis.HRM.hrm_auth import get_current_user
from config.database import Base, get_db
from main import app
from models.HRM.hrm_user_models import Menu, Role, RolePermission, User
from models.IMS.ims_stock_models import Item, Stock, StockLog

MANAGER, VIEWER, STOCK_ONLY, SALES = 1, 2, 3, 4   # 권한 그룹 번호


class ImsStockTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
        session = async_sessionmaker(self.engine, expire_on_commit=False)

        async def test_db():
            async with session() as db:
                yield db

        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with session() as db:
            db.add(Menu(h_menu_cd=2000, h_menu_nm="재고", h_menu_sort_no=1))
            db.add_all(Role(h_role_idx=idx, h_role_nm=f"그룹{idx}") for idx in (MANAGER, VIEWER, STOCK_ONLY, SALES))
            await db.flush()
            db.add_all(Menu(h_menu_cd=cd, h_menu_nm=nm, h_up_menu_cd=2000, h_biz_perm_cd=4, h_menu_sort_no=cd)
                       for cd, nm in ((2001, "품목 관리"), (2002, "재고 현황"), (2003, "판매 출고")))
            # (그룹, 업무, 작업): 업무 4 재고 / 14 재고 현황 조회 전용 / 3 영업, 작업 20 조회 / 30 등록 / 40 변경
            db.add_all(RolePermission(h_role_idx=r, h_biz_perm_cd=b, h_perm_func_cd=f) for r, b, f in (
                (MANAGER, 4, 20), (MANAGER, 4, 30), (MANAGER, 4, 40), (VIEWER, 4, 20), (STOCK_ONLY, 14, 20), (SALES, 3, 20)))
            db.add_all(Item(i_item_idx=idx, i_item_nm=nm, i_unit="EA", i_safety_qty=qty)
                       for idx, nm, qty in ((101, "모니터", 10), (102, "케이블", 9), (103, "허브", 5), (104, "박스", 0)))
            await db.flush()
            db.add_all(Stock(i_item_idx=idx, i_lot_cd=lot, i_on_hand=on_hand, i_reserved=reserved) for idx, lot, on_hand, reserved in (
                (101, "20261223-001", 4, 0), (101, "20261222-001", 8, 3), (101, "20261201-001", 0, 0),   # 가용 9 < 10 미달
                (102, "20261222-002", 9, 0)))                                                            # 가용 9 = 9 정상
            db.add_all(StockLog(i_log_type=t, i_item_idx=101, i_lot_cd=lot, i_log_qty=qty, s_po_idx=po, i_log_regi_dt=dt) for t, lot, qty, po, dt in (
                ("IN", "20261201-001", 5, 5001, datetime(2026, 12, 1, 9)), ("OUT", "20261201-001", 5, None, datetime(2026, 12, 2, 9)),
                ("IN", "20261222-001", 8, 5002, datetime(2026, 12, 22, 23, 59))))
            await db.commit()
        app.dependency_overrides[get_db] = test_db
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        app.dependency_overrides.clear()
        await self.engine.dispose()

    def login(self, role_idx):
        user = User(h_user_idx=1, h_user_id="tester", h_user_nm="테스터", h_dept_cd=10, h_user_dept_cd=10,
                    h_user_lead_yn="N", h_role_idx=role_idx)
        app.dependency_overrides[get_current_user] = lambda: user

    async def status(self, method, url, **kwargs):
        return (await self.client.request(method, url, **kwargs)).status_code

    # 다 나간 로트는 빠지고 오래된 로트부터 나온다
    async def test_stocks(self):
        self.login(VIEWER)
        rows = (await self.client.get("/ims/stocks")).json()
        self.assertEqual([(r["i_item_idx"], r["i_lot_cd"], r["available_qty"]) for r in rows],
                         [(101, "20261222-001", 5), (101, "20261223-001", 4), (102, "20261222-002", 9)])
        rows = (await self.client.get("/ims/stocks", params={"i_item_idx": 102})).json()
        self.assertEqual([r["i_lot_cd"] for r in rows], ["20261222-002"])

    # 가용수량이 안전재고와 같으면 정상, 재고가 없는 품목도 안전재고가 있으면 미달
    async def test_alerts(self):
        self.login(VIEWER)
        rows = (await self.client.get("/ims/stocks/alerts")).json()
        self.assertEqual([(r["i_item_idx"], r["available_qty"]) for r in rows], [(101, 9), (103, 0)])

    # 입고만 최근 순으로 나오고, 종료일 밤에 처리된 입고도 포함된다
    async def test_inbounds(self):
        self.login(VIEWER)

        async def lots(**params):
            return [(r["s_po_idx"], r["i_log_qty"], r["i_on_hand"]) for r in (await self.client.get("/ims/inbounds", params=params)).json()]

        self.assertEqual(await lots(), [(5002, 8, 8), (5001, 5, 0)])
        self.assertEqual(await lots(date_from="2026-12-02", date_to="2026-12-22"), [(5002, 8, 8)])
        self.assertEqual(await lots(date_to="2026-12-01"), [(5001, 5, 0)])
        self.assertEqual(await lots(i_item_idx=102), [])
        self.assertEqual(await self.status("GET", "/ims/inbounds?date_from=abc"), 422)
        self.assertEqual(await self.status("POST", "/ims/inbounds", json={}), 405)
        for role_idx in (STOCK_ONLY, SALES):
            self.login(role_idx)
            self.assertEqual(await self.status("GET", "/ims/inbounds"), 403)

    async def test_view_perm(self):
        urls = ("/ims/items", "/ims/stocks", "/ims/stocks/alerts")
        for url in urls:
            self.assertEqual(await self.status("GET", url), 401)
        for role_idx, expected in ((MANAGER, 200), (VIEWER, 200), (STOCK_ONLY, 200), (SALES, 403), (None, 403)):
            self.login(role_idx)
            for url in urls:
                self.assertEqual(await self.status("GET", url), expected, (role_idx, url))

    async def test_edit_perm(self):
        new = {"i_item_nm": "새 품목", "i_unit": "EA"}
        for role_idx in (VIEWER, STOCK_ONLY, SALES):
            self.login(role_idx)
            self.assertEqual(await self.status("POST", "/ims/items", json=new), 403)
            self.assertEqual(await self.status("PATCH", "/ims/items/101", json={"i_safety_qty": 1}), 403)
        self.login(MANAGER)
        self.assertEqual(await self.status("POST", "/ims/items", json=new), 201)
        self.assertEqual(await self.status("PATCH", "/ims/items/101", json={"i_safety_qty": 9}), 200)
        self.assertEqual(await self.status("POST", "/ims/items", json=new), 409)

    # 재고 수량은 담당자도 직접 바꿀 수 없다
    async def test_stock_is_read_only(self):
        self.login(MANAGER)
        self.assertEqual(await self.status("PATCH", "/ims/items/101", json={"i_on_hand": 999}), 422)
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            self.assertEqual(await self.status(method, "/ims/stocks", json={}), 405)


if __name__ == "__main__":
    unittest.main()
