# 세션 쿠키에 담을 서명된 토큰 만들기/읽기 (표준 라이브러리만 사용)
# 형식: base64url(JSON).base64url(HMAC-SHA256)  — JSON 안에 만료시각(exp)이 들어간다.

import base64
import hashlib
import hmac
import json
import secrets
import time
import warnings

from config.settings import settings

# SESSION_SECRET 이 비어 있으면 서버를 켤 때마다 새 키 → 재시작하면 로그인이 풀린다
if not settings.session_secret:
    warnings.warn("SESSION_SECRET 이 비어 있어요. 재시작하면 로그인이 풀리고, workers 를 여러 개 쓰면 로그인이 불안정해져요.")
_SECRET = (settings.session_secret or secrets.token_urlsafe(32)).encode()


def _b64(data: bytes) -> str:
    # bytes → 쿠키/주소에 써도 안전한 문자열 (끝의 = 는 제거)
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    # 위에서 제거한 = 를 다시 채우고 원래 bytes 로 되돌린다
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(body: str) -> str:
    # 서명: 비밀 키로 찍는 도장. 내용이 한 글자라도 바뀌면 서명이 달라져 위조를 알 수 있다
    return _b64(hmac.new(_SECRET, body.encode(), hashlib.sha256).digest())


def make_token(payload: dict, ttl_seconds: int) -> str:
    # {**payload, "exp": ...}: 기존 내용에 만료시각(현재 + 유효시간)을 덧붙인다
    body = _b64(json.dumps({**payload, "exp": int(time.time()) + ttl_seconds}, separators=(",", ":")).encode())
    return f"{body}.{_sign(body)}"


# 올바르고 만료되지 않았으면 payload(dict), 아니면 None
def read_token(token: str | None) -> dict | None:
    if not token or "." not in token:
        return None
    # "." 을 기준으로 앞(내용)과 뒤(서명)를 나눈다
    body, _, sig = token.partition(".")
    # bytes 로 비교: str 에 비ASCII 문자가 있으면 compare_digest 가 TypeError 를 던져 500 이 난다
    if not hmac.compare_digest(sig.encode(), _sign(body).encode()):
        return None
    try:
        payload = json.loads(_unb64(body))
    except ValueError:
        return None
    # 형식이 이상하거나 만료시각이 지났으면 거부
    if not isinstance(payload, dict) or payload.get("exp", 0) < time.time():
        return None
    return payload
