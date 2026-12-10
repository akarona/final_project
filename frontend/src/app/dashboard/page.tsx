"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, MenuNode, Me, User } from "@/lib/api";

// 메뉴 목록 그리기. 하위 메뉴가 있으면 자기 자신(MenuList)을 다시 써서 안쪽에 그린다
function MenuList({ nodes }: { nodes: MenuNode[] }) {
  return (
    <ul>
      {nodes.map((n) => (
        <li key={n.h_menu_cd}>
          <span>{n.h_menu_nm}</span>
          {n.children.length > 0 && <MenuList nodes={n.children} />}
        </li>
      ))}
    </ul>
  );
}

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
      .catch(async () => {
        // 세션 만료 등: 남은 쿠키를 먼저 지워야 proxy.ts 가 /login 을 다시 /dashboard 로 보내지 않는다
        await api("/auth/logout", { method: "POST" }).catch(() => {});
        router.replace("/login");
      });
  }, [router]);

  async function logout() {
    await api("/auth/logout", { method: "POST" });
    router.replace("/login");
  }

  return (
    <div className="layout">
      <nav className="side">
        <MenuList nodes={menus} />
      </nav>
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
    </div>
  );
}
