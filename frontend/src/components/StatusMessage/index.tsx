// 저장·삭제 같은 작업의 결과 문구. bad 는 실패 (모양은 globals.css 의 .perm .msg)
export type Message = { text: string; bad?: boolean };

export default function StatusMessage({ message }: { message: Message }) {
  if (!message.text) return null;
  return <p className={message.bad ? "msg bad" : "msg"} role="status">{message.text}</p>;
}
