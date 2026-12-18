// 체크할 수 있는 사용자 표. "추가한 사용자"와 "추가해야 할 사용자"가 같이 쓴다
import { User } from "@/lib/api";
import { deptName, positionName, RETIRED } from "@/lib/org";

type Props = {
  users: User[];
  emptyText: string;
  checked: Set<number>;                       // 체크한 직원 번호
  onChange: (next: Set<number>) => void;
  myIdx: number | undefined;                  // 로그인한 나 (내 권한은 바꿀 수 없다)
  disabled: boolean;                          // 보기만 가능한 경우
  roleName?: (u: User) => string;             // 주면 "현재 그룹" 칸을 보여준다
};

export default function UserTable({ users, emptyText, checked, onChange, myIdx, disabled, roleName }: Props) {
  // 체크할 수 있는 사람 (본인 제외)
  const pickable = disabled ? [] : users.filter((u) => u.h_user_idx !== myIdx).map((u) => u.h_user_idx);
  const count = pickable.filter((id) => checked.has(id)).length;

  // ids 를 한꺼번에 체크하거나 해제한다
  function set(ids: number[], on: boolean) {
    const next = new Set(checked);
    ids.forEach((id) => (on ? next.add(id) : next.delete(id)));
    onChange(next);
  }

  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>
              {/* 전체 선택: 지금 목록에 보이는 사람만. 일부만 체크되면 indeterminate(－ 모양) */}
              <input
                type="checkbox" aria-label="전체 선택" disabled={pickable.length === 0}
                checked={count > 0 && count === pickable.length}
                ref={(el) => { if (el) el.indeterminate = count > 0 && count < pickable.length; }}
                onChange={(e) => set(pickable, e.target.checked)}
              />
            </th>
            <th>아이디</th><th>이름</th><th>부서</th><th>직책</th>
            {roleName && <th>현재 그룹</th>}
          </tr>
        </thead>
        <tbody>
          {users.map((u) => {
            const mine = u.h_user_idx === myIdx;
            return (
              <tr key={u.h_user_idx}>
                <td>
                  <input
                    type="checkbox" aria-label={`${u.h_user_nm} 선택`} disabled={disabled || mine}
                    title={mine ? "본인의 권한은 바꿀 수 없습니다" : undefined}
                    checked={checked.has(u.h_user_idx)}
                    onChange={(e) => set([u.h_user_idx], e.target.checked)}
                  />
                </td>
                <td>{u.h_user_id}</td>
                <td>{u.h_user_nm}{mine && " (본인)"}{u.h_user_stat === RETIRED && " (퇴직)"}</td>
                <td>{deptName(u.h_dept_cd) ?? "-"}</td>
                <td>{positionName(u.h_user_lead_yn)}</td>
                {roleName && <td>{roleName(u)}</td>}
              </tr>
            );
          })}
          {users.length === 0 && <tr><td colSpan={roleName ? 6 : 5} className="empty">{emptyText}</td></tr>}
        </tbody>
      </table>
    </div>
  );
}
