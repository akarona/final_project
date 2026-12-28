# MySQL 연결(엔진)과 세션 생성. API마다 DB 세션을 꺼내 쓰는 get_db 함수

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from config.settings import settings

# db(settings에 입력된 주소로)에 엔진 연결
# engine: DB 연결 통로. pool_pre_ping 은 연결을 쓰기 전에 살아있는지 먼저 확인한다
engine = create_async_engine(settings.database_url, pool_pre_ping=True)

# 세션 메이커: 요청마다 DB 작업용 세션(작업 창구)을 생성
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    # commit(저장) 후에도 객체의 값을 DB 재조회 없이 읽을 수 있게
    expire_on_commit=False
)

# models의 테이블 클래스들이 공통으로 상속하는 부모 클래스
class Base(DeclarativeBase):
    pass

# 의존성 함수 생성
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        # yield: API 에 세션을 빌려주고, 요청이 끝나면 자동으로 닫는다
        yield session
