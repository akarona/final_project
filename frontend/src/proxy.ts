import { NextRequest, NextResponse } from "next/server";

// 백엔드가 심는 세션 쿠키 이름 (backend/apis/HRM/hrm_auth.py 의 SESSION_COOKIE)
const SESSION_COOKIE = "dash-session";

// 페이지를 열기 전에 먼저 실행되는 문지기 함수
export function proxy(req: NextRequest) {
  const loggedIn = req.cookies.has(SESSION_COOKIE);
  const { pathname } = req.nextUrl;

  // 개발용: SKIP_LOGIN=true 면 로그인 화면을 보여주지 않는다 (백엔드의 SKIP_LOGIN 도 같이 켜야 한다)
  if (process.env.SKIP_LOGIN === "true") {
    return pathname === "/login" ? NextResponse.redirect(new URL("/perm", req.url)) : NextResponse.next();
  }

  if (!loggedIn && pathname !== "/login") {
    return NextResponse.redirect(new URL("/login", req.url));
  }
  if (loggedIn && pathname === "/login") {
    return NextResponse.redirect(new URL("/dashboard", req.url));
  }
  return NextResponse.next();
}

// api, 정적 파일은 제외
export const config = {
  // 정규식: (?!...) 는 "이것으로 시작하는 주소는 빼고" 라는 뜻
  matcher: ["/((?!api|_next|favicon.ico).*)"],
};
