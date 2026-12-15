// 업무권한(가로줄 6개) × 작업(세로줄 5개) 체크표
import { Perms } from "@/lib/api";
import { AREAS, OPS } from "../constants";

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
          {AREAS.map(([area, areaName]) => {
            const label = `${areaName}업무관리권한`;
            return (
              <tr key={area}>
                <th>{label}</th>
                {OPS.map(([key, name]) => (
                  <td key={key} className="center">
                    <input
                      type="checkbox" aria-label={`${label} ${name}`} disabled={disabled}
                      checked={perms[area]?.includes(key) ?? false}
                      onChange={(e) => toggle(area, key, e.target.checked)}
                    />
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
