# FastAPI 앱의 시작점 (backend/ 바로 아래에 둔다)
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apis.CHATBOT.chatbot import chatbot_router
from apis.HRM.hrm_auth import auth_router
from apis.HRM.hrm_perm import perm_router
from apis.HRM.hrm_user import user_router
from apis.IMS.ims_inbound import inbound_router
from apis.IMS.ims_item import item_router
from apis.IMS.ims_stock import stock_router
from config.database import engine


# 앱이 켜지고 꺼질 때 실행할 코드 ──────────────────────────────
# lifespan: yield 위는 서버가 켜질 때, yield 아래는 꺼질 때 실행된다
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # DB 연결을 정리하고 종료
    await engine.dispose()


# FastAPI 생성 ────────────────────────────────────────────────
app = FastAPI(title="GenERP API", lifespan=lifespan)

# CORS 설정 ──────────────────────────────────────────────────
# 프론트(localhost:3000)가 백엔드(localhost:8000)를 부를 수 있게 허용한다.
# CORS: 브라우저는 기본적으로 다른 주소(포트 포함)로의 요청을 막는다
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,   # 세션 쿠키(dash-session)를 주고받으려면 필요
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록 ──────────────────────────────
app.include_router(auth_router)   # /auth/*      로그인
app.include_router(user_router)   # /hrm/user  직원 저장/조회/수정/삭제
app.include_router(perm_router)   # /hrm/perm  메뉴 권한 (그룹/배정/내 메뉴)
app.include_router(item_router)   # /ims/items  품목 조회/등록/수정
app.include_router(stock_router)  # /ims/stocks 재고 현황, 안전재고 미달 알림
app.include_router(inbound_router)  # /ims/inbounds 구매 입고 내역
app.include_router(chatbot_router)  # /chatbot    챗봇 (모든 모듈 공용)
