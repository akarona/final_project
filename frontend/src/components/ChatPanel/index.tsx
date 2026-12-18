"use client";

// 오른쪽 챗봇 영역 (시안: ERP_PERM_screen.html). 모든 모듈 화면이 같이 쓴다. AI 는 아직 연결 전
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, ChatAnswer, ModuleCd } from "@/lib/api";
import { explainError } from "@/lib/session";
import styles from "./ChatPanel.module.css";

type Turn = { q: string; a: string };

// module: 화면이 속한 모듈, context: 지금 보고 있는 화면 설명
export default function ChatPanel({ module, context }: { module: ModuleCd; context: string }) {
  const router = useRouter();
  const [open, setOpen] = useState(true);                      // 챗봇 영역이 열려 있는지
  const [text, setText] = useState("");                        // 입력칸에 쓰고 있는 글
  const [turns, setTurns] = useState<Turn[]>([]);              // 지금까지의 질문과 답변 (새로고침하면 사라진다)
  const [busy, setBusy] = useState(false);                     // 답변을 기다리는 중인지

  // 좁은 화면에서는 닫힌 상태로 시작
  useEffect(() => {
    if (window.matchMedia("(max-width:900px)").matches) setOpen(false);
  }, []);

  // 보내기 버튼 또는 Enter
  async function send(e: FormEvent) {
    e.preventDefault();   // 폼 제출 때 페이지가 새로 고쳐지지 않게
    const q = text.trim();
    if (!q || busy) return;       // 빈 칸이거나 앞 질문의 답을 기다리는 중이면 무시
    setTurns((list) => [...list, { q, a: "답변 중…" }]);
    setText("");
    setBusy(true);
    let a: string;
    try {
      const res = await api<ChatAnswer>("/chatbot/ask", { method: "POST", body: JSON.stringify({ module, question: q }) });
      a = `${res.answer} (이 화면에서 조회 가능: ${res.tools.join(", ")})`;
    } catch (err) {
      a = await explainError(err, router);      // 로그인이 풀렸으면(401) 로그인 화면으로 보낸다
    }
    // 방금 추가한 마지막 질문의 답을 채운다
    setTurns((list) => list.map((t, i) => (i === list.length - 1 ? { q: t.q, a } : t)));
    setBusy(false);
  }

  // 닫혀 있으면 다시 여는 버튼만 보여준다
  if (!open) {
    return <button type="button" className={styles.fab} onClick={() => setOpen(true)}>챗봇 열기</button>;
  }

  return (
    <aside className={styles.panel} aria-label="챗봇">
      <div className={styles.head}>
        <span>챗봇</span>
        <button type="button" className={styles.close} aria-label="챗봇 닫기" onClick={() => setOpen(false)}>×</button>
      </div>
      <div className={styles.context}><b>보고 있는 화면</b><br />{context}</div>

      {/* aria-live: 새 답변이 생기면 화면 낭독기가 읽어준다 */}
      <div className={styles.log} aria-live="polite">
        {turns.map((t, i) => (
          // 질문은 뒤에 붙기만 하므로 순번을 key 로 써도 된다
          <div key={i} className={styles.turn}>
            <div className={styles.q}>{t.q}</div>
            <div className={styles.a}>{t.a}</div>
          </div>
        ))}
      </div>

      {/* value + onChange: 입력칸의 값을 text 변수와 항상 같게 유지 */}
      <form className={styles.ask} onSubmit={send}>
        <input type="text" value={text} onChange={(e) => setText(e.target.value)} placeholder="질문 입력" aria-label="챗봇 질문" maxLength={1000} />
        <button type="submit" disabled={busy}>보내기</button>
      </form>
    </aside>
  );
}
