"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

// 로그인 화면. 성공하면 백엔드가 세션 쿠키를 심어 주고 대시보드로 이동한다
export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  // busy: 로그인 요청 중인지 여부 (버튼 중복 클릭 방지)
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    // 폼 제출 시 페이지가 새로고침되는 기본 동작을 막는다
    e.preventDefault();
    // 입력칸의 값을 name 으로 꺼낼 수 있게 모은다
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          h_user_id: f.get("id"),
          password: f.get("pw"),
          remember: f.get("remember") === "on",
          login_type: f.get("login_type"),
        }),
      });
      // 성공하면 대시보드로 이동 (replace: 뒤로가기로 로그인 화면에 안 돌아옴)
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "로그인에 실패했어요.");
    // finally: 성공하든 실패하든 항상 실행
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card" onSubmit={onSubmit}>
      <h1>GenERP 로그인</h1>
      <label>로그인 구분
        <select name="login_type" defaultValue="EMPLOYEE">
          <option value="EMPLOYEE">직원</option>
          <option value="PARTNER">협력사</option>
          <option value="CUSTOMER">고객사</option>
        </select>
      </label>
      <label>아이디<input type="text" name="id" required autoFocus /></label>
      <label>비밀번호<input type="password" name="pw" required /></label>
      <label><input type="checkbox" name="remember" /> 로그인 유지</label>
      {/* error 에 내용이 있을 때만 표시 */}
      {error && <p className="error">{error}</p>}
      <button disabled={busy}>{busy ? "로그인 중..." : "로그인"}</button>
    </form>
  );
}
