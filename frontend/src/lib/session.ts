// 로그인 세션 처리. 로그인이 필요한 화면들이 같이 쓴다
import { useRouter } from "next/navigation";
import { api } from "./api";

// 세션이 만료됐을 때: 로그아웃한 뒤 로그인 화면으로 보낸다
// 남은 쿠키를 먼저 지워야 proxy.ts 가 /login 을 다시 /dashboard 로 보내지 않는다 (무한 반복 방지)
export async function leaveExpiredSession(router: ReturnType<typeof useRouter>) {
  // 로그아웃 요청이 실패해도 로그인 화면으로는 이동한다
  await api("/auth/logout", { method: "POST" }).catch(() => {});
  router.replace("/login");
}
