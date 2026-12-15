"use client";

// 오른쪽 챗봇 영역 (시안: ERP_PERM_screen.html). 지금은 화면만 있고 답변 API 는 추후 연결
import { FormEvent, useEffect, useState } from "react";
import styles from "./ChatPanel.module.css";

const NOT_READY = "아직 챗봇이 연결되지 않았어요.";

// context: 지금 보고 있는 화면 설명
export default function ChatPanel({ context }: { context: string }) {
  const [open, setOpen] = useState(true);                      // 챗봇 영역이 열려 있는지
  const [text, setText] = useState("");                        // 입력칸에 쓰고 있는 글
  const [questions, setQuestions] = useState<string[]>([]);    // 지금까지 보낸 질문 (새로고침하면 사라진다)

  // 좁은 화면에서는 닫힌 상태로 시작
  useEffect(() => {
    if (window.matchMedia("(max-width:900px)").matches) setOpen(false);
  }, []);

  // 보내기 버튼 또는 Enter
  function send(e: FormEvent) {
    e.preventDefault();   // 폼 제출 때 페이지가 새로 고쳐지지 않게
    const q = text.trim();
    if (!q) return;       // 빈 칸이나 공백만 있으면 무시
    setQuestions((list) => [...list, q]);
    setText("");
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
        {questions.map((q, i) => (
          // 질문은 뒤에 붙기만 하므로 순번을 key 로 써도 된다
          <div key={i} className={styles.turn}>
            <div className={styles.q}>{q}</div>
            <div className={styles.a}>{NOT_READY}</div>
          </div>
        ))}
      </div>

      {/* value + onChange: 입력칸의 값을 text 변수와 항상 같게 유지 */}
      <form className={styles.ask} onSubmit={send}>
        <input type="text" value={text} onChange={(e) => setText(e.target.value)} placeholder="질문 입력" aria-label="챗봇 질문" />
        <button type="submit">보내기</button>
      </form>
    </aside>
  );
}
