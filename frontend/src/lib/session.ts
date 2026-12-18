// 로그인 세션 처리와 API 오류 처리. 로그인이 필요한 화면들이 같이 쓴다
import { useRouter } from "next/navigation";
import { api, ApiError } from "./api";

// 세션이 만료됐을 때: 로그아웃한 뒤 로그인 화면으로 보낸다
// 남은 쿠키를 먼저 지워야 proxy.ts 가 /login 을 다시 /dashboard 로 보내지 않는다 (무한 반복 방지)
export async function leaveExpiredSession(router: ReturnType<typeof useRouter>) {
  // 로그아웃 요청이 실패해도 로그인 화면으로는 이동한다
  await api("/auth/logout", { method: "POST" }).catch(() => {});
  router.replace("/login");
}

// API 오류 처리: 로그인이 풀렸으면(401) 로그인 화면으로 보내고, 화면에 보여줄 문구를 돌려준다
export async function explainError(e: unknown, router: ReturnType<typeof useRouter>): Promise<string> {
  if (!(e instanceof ApiError)) return "서버에 연결할 수 없어요.";
  if (e.status === 401) await leaveExpiredSession(router);
  return e.message;
}
