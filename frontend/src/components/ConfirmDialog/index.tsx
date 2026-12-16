"use client";

// 등록·수정·삭제 전에 사람이 내용을 확인하는 창 (CLAUDE.md 의 저장 규칙)
// 쓰는 법: const { confirm, dialog } = useConfirm();
//         if (!(await confirm({ ... }))) return;   // 화면 안에는 {dialog} 를 넣는다
import { useEffect, useRef, useState } from "react";

export type ConfirmRequest = {
  title: string;
  details: string[];    // 저장될 내용 또는 삭제 대상
  warning?: string;
  okText: string;       // 승인 버튼 글자: "등록" / "저장" / "삭제"
  danger?: boolean;     // 삭제처럼 되돌리기 어려운 작업
};

export function useConfirm() {
  const [request, setRequest] = useState<ConfirmRequest | null>(null);
  const ref = useRef<HTMLDialogElement>(null);
  const answer = useRef<((ok: boolean) => void) | null>(null);

  // 승인 버튼을 누르면 true, 취소·Esc 는 false
  function confirm(next: ConfirmRequest): Promise<boolean> {
    answer.current?.(false);
    setRequest(next);
    return new Promise((resolve) => { answer.current = resolve; });
  }

  useEffect(() => {
    const box = ref.current;
    if (!request || !box || box.open) return;
    box.returnValue = "";
    box.showModal();
  }, [request]);

  function close() {
    answer.current?.(ref.current?.returnValue === "ok");
    answer.current = null;
    setRequest(null);
  }

  const dialog = (
    <dialog ref={ref} className="confirm" onClose={close} aria-labelledby="confirm-title">
      {request && (
        <form method="dialog">
          <h2 id="confirm-title">{request.title}</h2>
          <ul>{request.details.map((line, i) => <li key={i}>{line}</li>)}</ul>
          {request.warning && <p className="msg bad">{request.warning}</p>}
          <div className="actions">
            {/* 처음 초점은 취소: Enter 를 잘못 눌러 저장되지 않게 */}
            <button className="plain" value="cancel" autoFocus>취소</button>
            <button className={request.danger ? "danger" : undefined} value="ok">{request.okText}</button>
          </div>
        </form>
      )}
    </dialog>
  );

  return { confirm, dialog };
}
