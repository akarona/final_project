// 권한 화면 두 개가 같이 쓰는 데이터: 메뉴, 권한 묶음, 직원, 로그인한 나
// use 로 시작하는 함수(Hook): 화면의 상태(useState)를 다루는 코드를 화면 파일 밖으로 뺀 것
import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError, Me, MenuNode, Role, User } from "@/lib/api";
import { findMenu } from "@/lib/menu";
import { leaveExpiredSession } from "@/lib/session";

// 두 화면을 오가도 선택한 묶음이 유지되도록 컴포넌트 밖에 기억해 둔다 (새로고침하면 사라진다)
let lastPicked: number | null = null;

export type Message = { text: string; bad?: boolean };

// menuCd: 지금 화면의 메뉴 코드. 그 메뉴를 볼 권한이 있을 때만 데이터를 불러온다
export function usePermData(menuCd: number) {
  const router = useRouter();
  const [menus, setMenus] = useState<MenuNode[] | null>(null);   // null = 아직 불러오기 전
  const [roles, setRoles] = useState<Role[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [me, setMe] = useState<Me | null>(null);
  const [picked, setPicked] = useState<number | null>(lastPicked);
  const [message, setMessage] = useState<Message>({ text: "" });
  const [busy, setBusy] = useState(false);                       // 저장 중에는 버튼을 막는다
  const [error, setError] = useState("");

  // 오류 처리: 로그인이 풀렸으면(401) 로그인 화면으로, 아니면 문구를 돌려준다
  const explain = useCallback(async (e: unknown) => {
    if (e instanceof ApiError && e.status === 401) await leaveExpiredSession(router);
    return e instanceof ApiError ? e.message : "서버에 연결할 수 없어요.";
  }, [router]);

  // useCallback: 화면을 다시 그려도 같은 함수를 계속 쓴다 (아래 useEffect 가 반복 실행되지 않게)
  const load = useCallback(async () => {
    setError("");
    try {
      const menu = await api<MenuNode[]>("/hrm/perm/menus");
      if (findMenu(menu, menuCd)) {
        const [r, u, m] = await Promise.all([
          api<Role[]>("/hrm/perm/roles"), api<User[]>("/hrm/user"), api<Me>("/auth/me"),
        ]);
        setRoles(r);
        setUsers(u);
        setMe(m);
      }
      setMenus(menu);
    } catch (e) {
      setError(await explain(e));
    }
  }, [menuCd, explain]);

  // 화면이 처음 나타날 때 한 번 불러온다
  useEffect(() => { load(); }, [load]);

  function pick(id: number | null) {
    lastPicked = id;
    setPicked(id);
    setMessage({ text: "" });
  }

  // 저장·삭제 같은 변경 작업: 실행 → 다시 불러오기 → 결과 문구. 성공하면 true
  async function run(work: () => Promise<string>): Promise<boolean> {
    setBusy(true);
    try {
      const text = await work();
      await load();
      setMessage({ text });
      return true;
    } catch (e) {
      setMessage({ text: await explain(e), bad: true });
      return false;
    } finally {
      setBusy(false);
    }
  }

  // 고른 묶음이 없거나 삭제됐으면 첫 번째 묶음
  const current: Role | undefined = roles.find((r) => r.h_role_idx === picked) ?? roles[0];
  // 이 화면에서 내가 쓸 수 있는 기능. undefined 면 볼 권한이 없다
  const funcs = menus ? findMenu(menus, menuCd)?.funcs : undefined;

  return { menus, funcs, roles, users, me, current, pick, run, busy, message, setMessage, error };
}
