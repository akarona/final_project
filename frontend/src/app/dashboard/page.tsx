"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import SideMenu from "@/components/SideMenu";
import ChatPanel from "@/components/ChatPanel";
import { api, MenuNode, Me, User } from "@/lib/api";
import { leaveExpiredSession } from "@/lib/session";

// 직원 목록 화면 (로그인 후 첫 화면)
// "use client"(맨 윗줄): 서버가 아닌 브라우저에서 동작하는 화면이라는 표시
export default function DashboardPage() {
  const router = useRouter();
  // useState: 값이 바뀌면 화면을 다시 그리는 변수. [현재값, 바꾸는 함수]
  const [me, setMe] = useState<Me | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [menus, setMenus] = useState<MenuNode[]>([]);

  // useEffect: 화면이 처음 나타난 뒤 실행 (여기서 데이터를 불러온다)
  useEffect(() => {
    // Promise.all: 세 요청을 동시에 보내고 모두 끝날 때까지 기다린다
    Promise.all([api<Me>("/auth/me"), api<User[]>("/hrm/user"), api<MenuNode[]>("/hrm/perm/menus")])
      .then(([m, u, menu]) => { setMe(m); setUsers(u); setMenus(menu); })
      // 세션 만료 등으로 실패하면 로그인 화면으로
      .catch(() => leaveExpiredSession(router));
  }, [router]);

  // 로그아웃 버튼: 백엔드가 세션 쿠키를 지운 뒤 로그인 화면으로
  async function logout() {
    await api("/auth/logout", { method: "POST" });
    router.replace("/login");
  }

  return (
    <div className="layout">
      <SideMenu menus={menus} />
      <div className="wrap">
        <div className="bar">
          <h1>직원 목록</h1>
          {/* me?. : 아직 정보를 못 받았으면(null) 오류 없이 비워둔다 */}
          <div>{me?.h_user_nm}님 <button onClick={logout}>로그아웃</button></div>
        </div>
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
