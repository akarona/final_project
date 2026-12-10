import { redirect } from "next/navigation";

// 로그인 여부에 따른 이동은 proxy.ts 가 처리한다.
export default function Home() {
  redirect("/dashboard");
}
