// 업무권한과 서브권한(가로줄 12개) × 작업(세로줄 5개) 체크표. 서브권한 줄은 조회만 고를 수 있다
import { Perms } from "@/lib/api";
import { OPS, ROWS } from "../constants";

type Props = { perms: Perms; disabled: boolean; onChange: (next: Perms) => void };

export default function PermGrid({ perms, disabled, onChange }: Props) {
  // 칸 하나를 켜거나 끈다
  // 규칙: 다른 작업을 켜면 조회도 켜지고, 조회를 끄면 그 업무의 작업이 모두 꺼진다
  function toggle(area: number, op: string, on: boolean) {
    const now = perms[area] ?? [];
    let next: string[];
    if (on) next = [...new Set([...now, op, "VIEW"])];
    else next = op === "VIEW" ? [] : now.filter((f) => f !== op);
    onChange({ ...perms, [area]: next });
  }

  return (
    <div className="scroll">
      <table>
        <thead>
          <tr><th>업무권한</th>{OPS.map(([key, name]) => <th key={key} className="center">{name}</th>)}</tr>
        </thead>
        <tbody>
          {ROWS.map(({ code, label, sub }) => (
            <tr key={code}>
              <th>{sub ? `└ ${label}` : label}</th>
              {OPS.map(([key, name]) => (
                <td key={key} className="center">
                  {sub && key !== "VIEW" ? "-" : (
                    <input
                      type="checkbox" aria-label={`${label} ${name}`} disabled={disabled}
                      checked={perms[code]?.includes(key) ?? false}
                      onChange={(e) => toggle(code, key, e.target.checked)}
                    />
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
