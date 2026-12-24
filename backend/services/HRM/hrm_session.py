# 로그인 세션을 서버 메모리에 보관한다. 쿠키에는 뜻 없는 세션 ID 만 담는다
# 서버를 다시 켜면 모두 로그아웃되고, 서버를 여러 개 띄우면 세션이 공유되지 않는다 (workers 1개로 실행)

import secrets
import time
from typing import NamedTuple


class Session(NamedTuple):
    h_user_idx: int     # 직원 번호
    expires: float      # 만료시각
    login_type: str     # 로그인 구분: EMPLOYEE(직원) / PARTNER(협력사) / CUSTOMER(고객사)


_sessions: dict[str, Session] = {}   # {세션 ID: 세션}

DEFAULT_LOGIN_TYPE = "EMPLOYEE"


# 새 세션을 만들고 ID 를 돌려준다
def create_session(h_user_idx: int, ttl_seconds: int, login_type: str = DEFAULT_LOGIN_TYPE) -> str:
    now = time.time()
    # 만료된 채로 남은 세션이 계속 쌓이지 않게 로그인할 때 비운다
    for sid in [sid for sid, session in _sessions.items() if session.expires <= now]:
        del _sessions[sid]
    sid = secrets.token_urlsafe(32)      # 추측할 수 없는 값
    _sessions[sid] = Session(h_user_idx, now + ttl_seconds, login_type)
    return sid


# 살아 있는 세션의 값, 없거나 만료됐으면 None
def _alive(sid: str | None) -> Session | None:
    found = _sessions.get(sid) if sid else None
    return found if found and found.expires > time.time() else None


# 살아 있는 세션이면 직원 번호, 아니면 None
def read_session(sid: str | None) -> int | None:
    found = _alive(sid)
    return found.h_user_idx if found else None


# 살아 있는 세션이면 로그인 구분, 아니면 None
def read_login_type(sid: str | None) -> str | None:
    found = _alive(sid)
    return found.login_type if found else None


def delete_session(sid: str | None) -> None:
    if sid:
        _sessions.pop(sid, None)
