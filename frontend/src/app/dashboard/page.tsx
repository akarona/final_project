"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import SideMenu from "@/components/SideMenu";
import ChatPanel from "@/components/ChatPanel";
import { api, MenuNode, User } from "@/lib/api";
import { explainError } from "@/lib/session";

// 직원 목록 화면 (로그인 후 첫 화면)
// "use client"(맨 윗줄): 서버가 아닌 브라우저에서 동작하는 화면이라는 표시
export default function DashboardPage() {
  const router = useRouter();
  // useState: 값이 바뀌면 화면을 다시 그리는 변수. [현재값, 바꾸는 함수]
  const [users, setUsers] = useState<User[]>([]);
  const [menus, setMenus] = useState<MenuNode[]>([]);
  const [error, setError] = useState("");

  // useEffect: 화면이 처음 나타난 뒤 실행 (여기서 데이터를 불러온다)
  useEffect(() => {
    // Promise.all: 두 요청을 동시에 보내고 모두 끝날 때까지 기다린다
    Promise.all([api<User[]>("/hrm/user"), api<MenuNode[]>("/hrm/perm/menus")])
      .then(([u, menu]) => { setUsers(u); setMenus(menu); })
      // 로그인이 풀렸으면(401) 로그인 화면으로 보내고, 그 밖의 오류는 화면에 보여준다
      .catch(async (e) => setError(await explainError(e, router)));
  }, [router]);

  return (
    <div className="layout">
      <SideMenu menus={menus} />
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
