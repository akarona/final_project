# .env를 읽어 DB 접속 정보와 API 키를 한곳에 모아둠

from pathlib import Path
from urllib.parse import quote

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env 파일 경로 저장 (프로젝트 최상위 폴더의 .env)
# parents[2]: 이 파일에서 위로 올라간 폴더 (0=config, 1=backend, 2=workspace)
DOTENV_PATH = Path(__file__).resolve().parents[2] / ".env"


# env 파일 읽어올 때 규격 정해두기
class Settings(BaseSettings):
    # extra="ignore": .env에 여기 없는 변수가 있어도 에러 없이 무시 (팀원이 다른 키를 추가해도 서버가 켜지게)
    model_config = SettingsConfigDict(env_file=DOTENV_PATH, env_file_encoding="utf-8", extra="ignore")

    # DB 관련 정보
    db_name: str = "final_project"
    db_user: str
    db_pwd: str
    db_host: str = "localhost"
    db_port: str = "3306"

    # 로그인·인증 관련 정보
    session_secret: str = ""        # 세션 쿠키 서명 키. 비어 있으면 서버를 켤 때마다 새로 만들어서 재시작하면 로그인이 풀려요
    skip_login: bool = False        # 개발용. true 면 로그인 없이 전산팀장으로 처리한다 (배포 환경에서는 절대 켜지 않는다)

    # 변수로 인식하게 해서 주소를 하나의 문자열로 리턴
    # @property: settings.database_url 처럼 괄호 없이 값처럼 읽는다
    @property
    def database_url(self) -> str:
        # quote(safe=""): 비밀번호에 @ : / # 나 공백이 있어도 주소가 깨지지 않게 변환
        # (quote_plus 는 공백을 '+' 로 바꾸는데 SQLAlchemy 는 이를 공백으로 되돌리지 않는다)
        return (
            f"mysql+aiomysql://{quote(self.db_user, safe='')}:{quote(self.db_pwd, safe='')}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset=utf8mb4"
        )


# 여기서 한 번만 만들고, 다른 파일은 이 settings 를 import 해서 쓴다
settings = Settings()
