"use client";

// 권한 변경 이력 화면
// 권한 그룹을 만들고·고치고·지우거나 직원을 그룹에 넣고 뺄 때마다 백엔드가 자동으로 남긴 기록을 최근 순으로 보여준다
// 전산팀장은 시스템 밖에서 바뀐 권한을 직접 적을 수도 있다 (확인 창 승인 후 저장)
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, MenuNode, PermLog, Role, User } from "@/lib/api";
import { findMenu, MENU } from "@/lib/menu";
import { explainError } from "@/lib/session";
import PageShell from "@/components/PageShell";
import StatusMessage, { Message } from "@/components/StatusMessage";
import { useConfirm } from "@/components/ConfirmDialog";

// 이력 구분 이름 (백엔드 hrm_perm_log.h_log_type 값과 같다)
const TYPES: Record<string, string> = {
  ROLE_CREATE: "그룹 만들기", ROLE_RENAME: "이름 변경", ROLE_PERMS: "권한 변경", ROLE_DELETE: "그룹 삭제",
  USER_ADD: "사용자 추가", USER_REMOVE: "사용자 삭제", MANUAL: "수동 입력",
};

const EMPTY_FORM = { h_role_nm: "", h_target_id: "", h_before: "", h_after: "" };

// 검색용: 공백을 없애고 소문자로
const plain = (text: string) => text.replace(/\s/g, "").toLowerCase();

export default function PermLogPage() {
  const router = useRouter();
  const [menus, setMenus] = useState<MenuNode[] | null>(null);   // null = 아직 불러오기 전
  const [logs, setLogs] = useState<PermLog[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [form, setForm] = useState(EMPTY_FORM);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<Message>({ text: "" });
  const { confirm, dialog } = useConfirm();

  // 화면이 처음 나타날 때 한 번 불러온다. 이 메뉴를 볼 권한이 있을 때만 이력을 읽는다
  useEffect(() => {
    (async () => {
      try {
        const menu = await api<MenuNode[]>("/hrm/perm/menus");
        const node = findMenu(menu, MENU.PERM_LOG);
        if (node) setLogs(await api<PermLog[]>("/hrm/perm/log"));
        // 수동 입력 선택 목록(그룹, 직원). 입력 권한이 있을 때만 읽는다
        if (node?.funcs.includes("CREATE")) {
          const [roleList, userList] = await Promise.all([api<Role[]>("/hrm/perm/roles"), api<User[]>("/hrm/user")]);
          setRoles(roleList);
          setUsers(userList);
        }
        setMenus(menu);
      } catch (e) {
        setError(await explainError(e, router));
      }
    })();
  }, [router]);

  const canAdd = !!menus && !!findMenu(menus, MENU.PERM_LOG)?.funcs.includes("CREATE");

  // 사람이 적은 이력은 확인 창에서 내용을 확인한 뒤에만 저장한다
  async function addLog(e: React.FormEvent) {
    e.preventDefault();
    const f = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v.trim()])) as typeof EMPTY_FORM;
    if (!f.h_after) {
      setMessage({ text: "변경 후를 선택해 주세요.", bad: true });
      return;
    }
    if (f.h_after === f.h_role_nm) {
      setMessage({ text: "권한 그룹과 같은 그룹은 변경 후로 선택할 수 없어요.", bad: true });
      return;
    }
    const agreed = await confirm({
      title: "권한 변경 이력을 수동으로 등록할까요?",
      details: [`권한 그룹: ${f.h_role_nm || "-"}`, `대상 사용자: ${f.h_target_id || "-"}`,
        `변경 전: ${f.h_before || "-"}`, `변경 후: ${f.h_after}`],
      warning: "이력은 등록하면 고치거나 지울 수 없습니다. 실제 권한은 바뀌지 않고 기록만 남습니다.", okText: "등록",
    });
    if (!agreed) return;
    setBusy(true);
    try {
      const made = await api<PermLog>("/hrm/perm/log", { method: "POST", body: JSON.stringify(f) });
      setLogs((old) => [made, ...old]);
      setForm(EMPTY_FORM);
      setMessage({ text: "이력을 등록했습니다." });
    } catch (err) {
      setMessage({ text: await explainError(err, router), bad: true });
    } finally {
      setBusy(false);
    }
  }

  const set = (key: keyof typeof EMPTY_FORM) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((old) => ({ ...old, [key]: e.target.value }));

  // 권한 그룹을 바꿨는데 변경 후가 같은 그룹이면 변경 후를 비운다
  function pickRole(e: React.ChangeEvent<HTMLSelectElement>) {
    const name = e.target.value;
    setForm((old) => ({ ...old, h_role_nm: name, h_after: old.h_after === name ? "" : old.h_after }));
  }

  const word = plain(search);
  const found = logs.filter((l) =>
    [l.h_log_regi_id, TYPES[l.h_log_type], l.h_role_nm, l.h_target_id, l.h_target_nm, l.h_before, l.h_after]
      .some((v) => plain(v ?? "").includes(word)));

  return (
    <PageShell
      menus={menus} allowed={menus !== null && !!findMenu(menus, MENU.PERM_LOG)} error={error}
      title="권한 변경 이력" note="권한 그룹과 사용자 배정을 바꾼 기록입니다. 시스템 밖에서 바뀐 것은 직접 적을 수 있고, 최근 순으로 보여주며 고치거나 지울 수 없습니다."
      module="HRM"
      context="권한 변경 이력"
    >
      {dialog}
      {canAdd && (
        <section className="panel">
          <header><h2>이력 수동 입력</h2></header>
          <form onSubmit={addLog} className="actions">
            <select value={form.h_role_nm} onChange={pickRole} aria-label="권한 그룹">
              <option value="">권한 그룹 (선택)</option>
              {roles.map((r) => <option key={r.h_role_idx} value={r.h_role_nm}>{r.h_role_nm}</option>)}
            </select>
            <select value={form.h_target_id} onChange={set("h_target_id")} aria-label="대상 사용자 아이디">
              <option value="">대상 사용자 (선택)</option>
              {users.map((u) => <option key={u.h_user_idx} value={u.h_user_id}>{u.h_user_nm}({u.h_user_id})</option>)}
            </select>
            <input value={form.h_before} onChange={set("h_before")} maxLength={2000} placeholder="변경 전 (선택)" aria-label="변경 전" />
            {/* 위에서 고른 권한 그룹으로는 바꿀 수 없으므로 선택 불가 */}
            <select value={form.h_after} onChange={set("h_after")} aria-label="변경 후" required>
              <option value="">변경 후 (필수)</option>
              {roles.map((r) => (
                <option key={r.h_role_idx} value={r.h_role_nm} disabled={r.h_role_nm === form.h_role_nm}>{r.h_role_nm}</option>
              ))}
            </select>
            <button type="submit" disabled={busy}>등록</button>
          </form>
          <StatusMessage message={message} />
        </section>
      )}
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
                  <td>{l.h_log_regi_dt.replace("T", " ").slice(0, 16)}</td>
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
    </PageShell>
  );
}
