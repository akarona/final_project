// 권한 그룹 목록 표. 줄을 누르면 그 그룹을 고른다
import { Role } from "@/lib/api";
import { ROWS } from "../constants";

// 그룹이 할 수 있는 업무 이름 (조회권한이 있는 업무)
function areasOf(role: Role): string {
  const names = ROWS.filter((r) => role.perms[r.code]?.includes("VIEW")).map((r) => r.name);
  return names.join(", ") || "없음";
}

type Props = { roles: Role[]; current: Role | undefined; onSelect: (id: number) => void };

export default function RoleTable({ roles, current, onSelect }: Props) {
  return (
    <section className="panel">
      <h2>권한 그룹 목록</h2>
      {roles.length === 0 ? <p>아직 권한 그룹이 없어요. 업무권한관리에서 먼저 만들어 주세요.</p> : (
        <div className="scroll">
          <table>
            <thead><tr><th>권한 그룹</th><th>할 수 있는 업무</th><th>사용자</th></tr></thead>
            <tbody>
              {roles.map((r) => (
                <tr key={r.h_role_idx} className={r === current ? "sel clickable" : "clickable"} onClick={() => onSelect(r.h_role_idx)}>
                  <td><button type="button" className="link" aria-pressed={r === current}>{r.h_role_nm}</button></td>
                  <td>{areasOf(r)}</td>
                  <td>{r.user_count}명</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
