// 이력 수동 입력: 시스템 밖에서 바뀐 권한을 직접 적는다 (확인 창 승인 후 저장)
import { useState } from "react";
import { api, PermLog, Role, User } from "@/lib/api";
import StatusMessage from "@/components/StatusMessage";
import { useConfirm } from "@/components/ConfirmDialog";
import { useAction } from "@/hooks/useAction";

const EMPTY_FORM = { h_role_nm: "", h_target_id: "", h_before: "", h_after: "" };

type Props = { roles: Role[]; users: User[]; onAdded: (log: PermLog) => void };

export default function ManualLogForm({ roles, users, onAdded }: Props) {
  const [form, setForm] = useState(EMPTY_FORM);
  const { busy, message, setMessage, run } = useAction();
  const { confirm, dialog } = useConfirm();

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
    run(async () => {
      onAdded(await api<PermLog>("/hrm/perm/log", { method: "POST", body: JSON.stringify(f) }));
      setForm(EMPTY_FORM);
      return "이력을 등록했습니다.";
    });
  }

  const set = (key: keyof typeof EMPTY_FORM) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((old) => ({ ...old, [key]: e.target.value }));

  // 권한 그룹을 바꿨는데 변경 후가 같은 그룹이면 변경 후를 비운다
  function pickRole(e: React.ChangeEvent<HTMLSelectElement>) {
    const name = e.target.value;
    setForm((old) => ({ ...old, h_role_nm: name, h_after: old.h_after === name ? "" : old.h_after }));
  }

  return (
    <>
      {dialog}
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
    </>
  );
}
