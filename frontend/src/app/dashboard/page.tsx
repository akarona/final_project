"use client";

import { useCallback, useState } from "react";
import SideMenu from "@/components/SideMenu";
import ChatPanel from "@/components/ChatPanel";
import { api, User } from "@/lib/api";
import { fetchMenus, usePageData } from "@/hooks/usePageData";

// 직원 목록 화면 (로그인 후 첫 화면)
// "use client"(맨 윗줄): 서버가 아닌 브라우저에서 동작하는 화면이라는 표시
export default function DashboardPage() {
  // useState: 값이 바뀌면 화면을 다시 그리는 변수. [현재값, 바꾸는 함수]
  const [users, setUsers] = useState<User[]>([]);

  // Promise.all: 두 요청을 동시에 보내고 모두 끝날 때까지 기다린다
  const load = useCallback(async () => {
    const [list, menu] = await Promise.all([api<User[]>("/hrm/user"), fetchMenus()]);
    setUsers(list);
    return menu;
  }, []);
  // 로그인이 풀렸으면(401) 로그인 화면으로 보내고, 그 밖의 오류는 error 에 담긴다
  const { menus, error } = usePageData(load);

  return (
    <div className="layout">
      <SideMenu menus={menus ?? []} />
      <div className="wrap">
        <div className="bar">
          <h1>직원 목록</h1>
        </div>
        {error && <p className="error">{error}</p>}
        <table>
          <thead><tr><th>아이디</th><th>이름</th><th>구분</th><th>상태</th></tr></thead>
          <tbody>
            {/* map: 직원 수만큼 줄을 만든다. key 는 각 줄을 구분하는 고유값 */}
            {users.map((u) => (
              <tr key={u.h_user_idx}>
                <td>{u.h_user_id}</td><td>{u.h_user_nm}</td>
                <td>{u.h_user_divi}</td><td>{u.h_user_stat}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ChatPanel module="HRM" context="직원 목록" />
    </div>
  );
}
