# 로그인 가드레일: 로그인 시도 횟수 제한
# (SKIP_LOGIN 을 이 PC 에서만 허용하는 기능은 아래에 주석으로 꺼 두었다)

# import ipaddress

from fastapi import HTTPException  # , Request

from services.rate_limit import RateLimiter

WINDOW = 5 * 60
# 접속 주소는 세는 기준으로 쓰지 않는다. 화면 서버(Next)를 거치면 모두 같은 주소로 보이고,
# 접속자가 x-forwarded-for 를 지어내면 그대로 전달되기 때문이다
_per_account = RateLimiter(5, WINDOW)    # 아이디마다 5번: 한 계정의 비밀번호 대입을 막는다
_total = RateLimiter(100, WINDOW)        # 전체 100번: 아이디를 바꿔 가며 시도하는 것을 막는다
TOO_MANY = "로그인 시도가 너무 많아요. 잠시 후 다시 해 주세요."
_ALL = "login"    # _total 은 아이디와 상관없이 한 곳에 센다


# [꺼 둠] 다시 켜는 방법은 apis/HRM/hrm_auth.py 의 get_current_user 주석 참고
# def _is_loopback(address: str) -> bool:
#     try:
#         ip = ipaddress.ip_address(address.strip())
#     except ValueError:
#         return False
#     return (getattr(ip, "ipv4_mapped", None) or ip).is_loopback
#
#
# # 요청이 이 PC 에서 왔는지. 백엔드를 직접 부른 다른 PC 를 막는다
# # 화면 서버(Next)를 거친 요청은 구분할 수 없어서, 개발 화면 서버는 이 PC 에만 열어 둔다 (package.json 의 -H)
# def is_local_request(request: Request) -> bool:
#     if request.client is None:
#         return False
#     addresses = [request.client.host]
#     for value in request.headers.getlist("x-forwarded-for"):
#         addresses.extend(value.split(","))
#     return all(_is_loopback(a) for a in addresses)


def _account(h_user_id: str) -> str:
    # DB 는 아이디의 대소문자를 구분하지 않으므로 같은 계정으로 센다
    return h_user_id.strip().casefold()


# 비밀번호를 확인하기 전에 호출한다 (먼저 세어야 동시에 보낸 요청도 한도에 걸린다)
def check_login_attempt(h_user_id: str) -> None:
    if not _total.hit(_ALL):
        raise HTTPException(status_code=429, detail=TOO_MANY)
    if not _per_account.hit(_account(h_user_id)):
        _total.release(_ALL)
        raise HTTPException(status_code=429, detail=TOO_MANY)


def login_succeeded(h_user_id: str) -> None:
    _per_account.reset(_account(h_user_id))
    _total.release(_ALL)      # 성공한 로그인은 전체 한도를 쓰지 않는다
