"use client";

// 사용자추가 화면: 위에서 새 직원 계정을 등록하고, 아래에서 사용자 목록을 본다
// (등록은 전산팀장 전용. 실제 검사는 백엔드가 한다)
import { useCallback, useState } from "react";
import PageShell from "@/components/PageShell";
import { api, User } from "@/lib/api";
import { menuFuncs, MENU } from "@/lib/menu";
import { fetchMenus, usePageData } from "@/hooks/usePageData";
import UserForm from "./_components/UserForm";
import UserList from "./_components/UserList";

export default function UserAddPage() {
  const [users, setUsers] = useState<User[]>([]);

  // 메뉴(권한 확인용)와 사용자 목록을 동시에 불러온다
  const load = useCallback(async () => {
    const [menu, list] = await Promise.all([fetchMenus(), api<User[]>("/hrm/user")]);
    setUsers(list);
    return menu;
  }, []);
  const { menus, error } = usePageData(load);

  const canCreate = menuFuncs(menus, MENU.USER_ADD)?.includes("CREATE") ?? false;

  return (
    <PageShell
      menus={menus} allowed={canCreate} error={error}
      title="사용자추가" note="새 직원의 계정을 만듭니다. 업무 권한은 만든 뒤에 업무권한사용자관리에서 줍니다."
      module="HRM"
      context="사용자추가"
    >
      <UserForm onAdded={(made) => setUsers((list) => [...list, made])} />
      <UserList users={users} />
    </PageShell>
  );
}
