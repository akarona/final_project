// 권한 변경 이력 표와 검색
import { useState } from "react";
import { PermLog } from "@/lib/api";
import { plain, shortDateTime } from "@/lib/text";
import { TYPES } from "../types";

export default function LogTable({ logs }: { logs: PermLog[] }) {
  const [search, setSearch] = useState("");
  const word = plain(search);
  const found = logs.filter((l) =>
    [l.h_log_regi_id, TYPES[l.h_log_type], l.h_role_nm, l.h_target_id, l.h_target_nm, l.h_before, l.h_after]
      .some((v) => plain(v ?? "").includes(word)));

  return (
    <section className="panel">
      <header><h2>변경 이력 {logs.length}건</h2></header>
      <input
        type="search" className="search" autoComplete="off" value={search} onChange={(e) => setSearch(e.target.value)}
        placeholder="변경자, 구분, 그룹, 사용자, 내용으로 검색" aria-label="권한 변경 이력 검색"
      />
      <div className="scroll">
        <table>
          <thead>
            <tr><th>일시</th><th>변경자</th><th>구분</th><th>권한 그룹</th><th>대상 사용자</th><th>변경 전</th><th>변경 후</th></tr>
          </thead>
          <tbody>
            {found.map((l) => (
              <tr key={l.h_log_idx}>
                <td>{shortDateTime(l.h_log_regi_dt)}</td>
                <td>{l.h_log_regi_id ?? "-"}</td>
                <td>{TYPES[l.h_log_type] ?? l.h_log_type}</td>
                <td>{l.h_role_nm ?? "-"}</td>
                <td>{l.h_target_nm ? `${l.h_target_nm}(${l.h_target_id})` : "-"}</td>
                <td>{l.h_before ?? "-"}</td>
                <td>{l.h_after ?? "-"}</td>
              </tr>
            ))}
            {found.length === 0 && (
              <tr><td colSpan={7} className="empty">{logs.length ? "검색 결과가 없습니다." : "아직 변경 이력이 없습니다."}</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
