// 저장·삭제 같은 변경 작업의 공통 상태: 저장 중 표시, 결과 문구, 오류 처리
import { useState } from "react";
import { useRouter } from "next/navigation";
import { explainError } from "@/lib/session";
import { Message } from "@/components/StatusMessage";

export function useAction() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);                       // 저장 중에는 버튼을 막는다 (두 번 저장 방지)
  const [message, setMessage] = useState<Message>({ text: "" });

  // work 는 성공했을 때 보여줄 문구를 돌려준다. 성공하면 true
  async function run(work: () => Promise<string>): Promise<boolean> {
    setBusy(true);
    try {
      setMessage({ text: await work() });
      return true;
    } catch (e) {
      // 아이디 중복(409) 등은 백엔드가 보낸 문구를 그대로 보여준다
      setMessage({ text: await explainError(e, router), bad: true });
      return false;
    } finally {
      setBusy(false);
    }
  }

  return { busy, message, setMessage, run };
}
