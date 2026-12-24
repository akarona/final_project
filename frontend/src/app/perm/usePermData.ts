// 권한 화면 두 개가 같이 쓰는 데이터: 메뉴, 권한 그룹, 직원, 로그인한 나
// use 로 시작하는 함수(Hook): 화면의 상태(useState)를 다루는 코드를 화면 파일 밖으로 뺀 것
import { useCallback, useState } from "react";
import { api, Me, Role, User } from "@/lib/api";
import { findMenu, menuFuncs } from "@/lib/menu";
import { useAction } from "@/hooks/useAction";
import { fetchMenus, usePageData } from "@/hooks/usePageData";

// 두 화면을 오가도 선택한 그룹이 유지되도록 컴포넌트 밖에 기억해 둔다 (새로고침하면 사라진다)
let lastPicked: number | null = null;

// menuCd: 지금 화면의 메뉴 코드. 그 메뉴를 볼 권한이 있을 때만 데이터를 불러온다
export function usePermData(menuCd: number) {
  const [roles, setRoles] = useState<Role[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [me, setMe] = useState<Me | null>(null);
  const [picked, setPicked] = useState<number | null>(lastPicked);
  const action = useAction();

  // useCallback: 화면을 다시 그려도 같은 함수를 계속 쓴다 (불러오기가 반복 실행되지 않게)
  const load = useCallback(async () => {
    const menu = await fetchMenus();
    if (findMenu(menu, menuCd)) {
      const [r, u, m] = await Promise.all([
        api<Role[]>("/hrm/perm/roles"), api<User[]>("/hrm/user"), api<Me>("/auth/me"),
      ]);
      setRoles(r);
      setUsers(u);
      setMe(m);
    }
    return menu;
  }, [menuCd]);
  const { menus, error, reload } = usePageData(load);

  function pick(id: number | null) {
    lastPicked = id;
    setPicked(id);
    action.setMessage({ text: "" });
  }

  // 저장·삭제 같은 변경 작업: 실행 → 다시 불러오기 → 결과 문구. 성공하면 true
  const run = (work: () => Promise<string>) => action.run(async () => {
    const text = await work();
    await reload();
    return text;
  });

  // 고른 그룹이 없거나 삭제됐으면 첫 번째 그룹
  const current: Role | undefined = roles.find((r) => r.h_role_idx === picked) ?? roles[0];
  // 이 화면에서 내가 쓸 수 있는 기능. undefined 면 볼 권한이 없다
  const funcs = menuFuncs(menus, menuCd);
  const { busy, message, setMessage } = action;

  return { menus, funcs, roles, users, me, current, pick, run, busy, message, setMessage, error };
}
