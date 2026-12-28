// 사용자 목록 표 (최근에 추가한 사람이 위)
import { User } from "@/lib/api";
import { deptName, positionName, userTypeName } from "@/lib/org";

export default function UserList({ users }: { users: User[] }) {
  // [...users]: 원본은 두고 복사본을 정렬한다. 번호가 클수록 최근에 만든 계정
  const sorted = [...users].sort((a, b) => b.h_user_idx - a.h_user_idx);
  return (
    <section className="panel">
      <h2>사용자 목록 {users.length}명</h2>
      <div className="scroll">
        <table>
          <thead>
            <tr><th>아이디</th><th>이름</th><th>부서</th><th>직책</th><th>계정 유형</th><th>상태</th><th>등록일</th></tr>
          </thead>
          <tbody>
            {sorted.map((u) => (
              <tr key={u.h_user_idx}>
                <td>{u.h_user_id}</td>
                <td>{u.h_user_nm}</td>
                <td>{deptName(u.h_dept_cd) ?? "-"}</td>
                <td>{positionName(u.h_user_lead_yn)}</td>
                <td>{userTypeName(u.h_user_type)}</td>
                <td>{u.h_user_stat ?? "-"}</td>
                {/* "2026-12-11 16:00:00" 에서 앞의 날짜 10글자만 */}
                <td>{u.h_user_regi_dt?.slice(0, 10) ?? "-"}</td>
              </tr>
            ))}
            {users.length === 0 && <tr><td colSpan={7} className="empty">등록된 사용자가 없습니다.</td></tr>}
          </tbody>
        </table>
      </div>
    </section>
  );
}
