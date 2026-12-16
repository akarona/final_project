// 업무 화면의 공통 틀: 왼쪽 메뉴 + 제목 + 본문 + 오른쪽 챗봇
import SideMenu from "@/components/SideMenu";
import ChatPanel from "@/components/ChatPanel";
import { MenuNode, ModuleCd } from "@/lib/api";

type Props = {
  menus: MenuNode[] | null;    // null = 아직 불러오기 전
  allowed: boolean;            // 이 화면을 볼 권한이 있는지
  error: string;               // 불러오기 오류
  title: string;
  note: string;                // 제목 아래 설명
  module: ModuleCd;            // 이 화면이 속한 모듈 (챗봇이 쓸 도구를 정한다)
  context: string;             // 챗봇에게 알려줄 "지금 보고 있는 화면"
  children: React.ReactNode;
};

export default function PageShell({ menus, allowed, error, title, note, module, context, children }: Props) {
  if (menus === null) {
    return <div className="wrap">{error ? <p className="error">{error}</p> : "불러오는 중…"}</div>;
  }
  return (
    <div className="layout">
      <SideMenu menus={menus} />
      <main className="wrap perm">
        <div className="top">
          <h1>{title}</h1>
          <p>{note}</p>
        </div>
        {error && <p className="error">{error}</p>}
        {allowed ? children : <p>이 화면을 볼 권한이 없어요.</p>}
      </main>
      <ChatPanel module={module} context={context} />
    </div>
  );
}
