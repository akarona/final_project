"use client";

// 권한 변경 이력 화면
// 권한 그룹을 만들고·고치고·지우거나 직원을 그룹에 넣고 뺄 때마다 백엔드가 자동으로 남긴 기록을 최근 순으로 보여준다
// 전산팀장은 시스템 밖에서 바뀐 권한을 직접 적을 수도 있다 (확인 창 승인 후 저장)
import { useCallback, useState } from "react";
import { api, PermLog, Role, User } from "@/lib/api";
import { menuFuncs, MENU } from "@/lib/menu";
import { fetchMenus, usePageData } from "@/hooks/usePageData";
import PageShell from "@/components/PageShell";
import LogTable from "./_components/LogTable";
import ManualLogForm from "./_components/ManualLogForm";

export default function PermLogPage() {
  const [logs, setLogs] = useState<PermLog[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [users, setUsers] = useState<User[]>([]);

  // 이 메뉴를 볼 권한이 있을 때만 이력을 읽는다
  const load = useCallback(async () => {
    const menu = await fetchMenus();
    const funcs = menuFuncs(menu, MENU.PERM_LOG);
    if (funcs) setLogs(await api<PermLog[]>("/hrm/perm/log"));
    // 수동 입력 선택 목록(그룹, 직원). 입력 권한이 있을 때만 읽는다
    if (funcs?.includes("CREATE")) {
      const [roleList, userList] = await Promise.all([api<Role[]>("/hrm/perm/roles"), api<User[]>("/hrm/user")]);
      setRoles(roleList);
      setUsers(userList);
    }
    return menu;
  }, []);
  const { menus, error } = usePageData(load);

  const funcs = menuFuncs(menus, MENU.PERM_LOG);
  const canAdd = funcs?.includes("CREATE") ?? false;

  return (
    <PageShell
      menus={menus} allowed={funcs !== undefined} error={error}
      title="권한 변경 이력" note="권한 그룹과 사용자 배정을 바꾼 기록입니다. 시스템 밖에서 바뀐 것은 직접 적을 수 있고, 최근 순으로 보여주며 고치거나 지울 수 없습니다."
      module="HRM"
      context="권한 변경 이력"
    >
      {canAdd && <ManualLogForm roles={roles} users={users} onAdded={(log) => setLogs((old) => [log, ...old])} />}
      <LogTable logs={logs} />
    </PageShell>
  );
}
