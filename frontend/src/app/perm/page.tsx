"use client";

// 업무권한관리 화면 (시안: ERP_PERM_screen.html)
// 권한 그룹을 고르고, 그 그룹이 할 수 있는 작업을 체크한 뒤 저장한다
import { useState } from "react";
import { api, Perms, Role } from "@/lib/api";
import { usePermData } from "./usePermData";
import { AREAS, OPS } from "./constants";
import { MENU } from "@/lib/menu";
import PageShell from "@/components/PageShell";
import StatusMessage from "@/components/StatusMessage";
import { useConfirm } from "@/components/ConfirmDialog";
import PermGrid from "./_components/PermGrid";

// 저장 전 변경 내용 { 그룹번호: 권한 }. 다른 화면에 다녀와도 남도록 컴포넌트 밖에도 기억한다
let keptDrafts: Record<number, Perms> = {};

// 두 권한이 같은지: 모든 칸을 하나씩 비교
function samePerms(a: Perms, b: Perms): boolean {
  return AREAS.every(([area]) => OPS.every(([op]) => !!a[area]?.includes(op) === !!b[area]?.includes(op)));
}

export default function PermRolesPage() {
  const { menus, funcs, roles, current, pick, run, busy, message, setMessage, error } = usePermData(MENU.PERM_ROLES);
  const [drafts, setDrafts] = useState(keptDrafts);
  const { confirm, dialog } = useConfirm();

  // draft 가 undefined 면 그 그룹의 저장 전 내용을 버린다
  function setDraft(id: number, draft: Perms | undefined) {
    const next = { ...drafts };
    if (draft) next[id] = draft;
    else delete next[id];
    keptDrafts = next;
    setDrafts(next);
  }

  const isUnsaved = (r: Role) => drafts[r.h_role_idx] !== undefined && !samePerms(drafts[r.h_role_idx], r.perms);

  // "새 그룹 1", "새 그룹 2" … 중에서 아직 없는 이름으로 만든다
  async function addRole() {
    let n = 1;
    while (roles.some((r) => r.h_role_nm === `새 그룹 ${n}`)) n++;
    if (!(await confirm({ title: "권한 그룹을 등록할까요?", details: [`이름: 새 그룹 ${n}`], okText: "등록" }))) return;
    run(async () => {
      const made = await api<Role>("/hrm/perm/roles", { method: "POST", body: JSON.stringify({ h_role_nm: `새 그룹 ${n}` }) });
      pick(made.h_role_idx);
      return "새 그룹을 만들었습니다. 이름을 정하고 권한을 체크해 주세요.";
    });
  }

  // 이름 칸에서 벗어나거나 Enter 를 누르면 저장. 실패하면 원래 이름으로 되돌린다
  async function rename(role: Role, input: HTMLInputElement) {
    const name = input.value.trim();
    if (name === role.h_role_nm) return;
    if (!name) {
      input.value = role.h_role_nm;
      setMessage({ text: "그룹 이름을 입력해 주세요.", bad: true });
      return;
    }
    const agreed = await confirm({
      title: "그룹 이름을 수정할까요?", details: [`변경 전: ${role.h_role_nm}`, `변경 후: ${name}`], okText: "수정",
    });
    if (!agreed) {
      input.value = role.h_role_nm;
      return;
    }
    const ok = await run(async () => {
      await api(`/hrm/perm/roles/${role.h_role_idx}`, { method: "PATCH", body: JSON.stringify({ h_role_nm: name }) });
      return "이름을 바꿨습니다.";
    });
    if (!ok) input.value = role.h_role_nm;
  }

  async function remove(role: Role) {
    if (role.user_count > 0) {
      setMessage({ text: `이 그룹을 가진 사용자가 ${role.user_count}명이라 삭제할 수 없습니다. 업무권한사용자관리에서 먼저 빼 주세요.`, bad: true });
      return;
    }
    const agreed = await confirm({
      title: "권한 그룹을 삭제할까요?", details: [`삭제 대상: ${role.h_role_nm}`],
      warning: "삭제하면 되돌릴 수 없습니다.", okText: "삭제", danger: true,
    });
    if (!agreed) return;
    run(async () => {
      await api(`/hrm/perm/roles/${role.h_role_idx}`, { method: "DELETE" });
      setDraft(role.h_role_idx, undefined);
      pick(null);
      return `"${role.h_role_nm}" 그룹을 삭제했습니다.`;
    });
  }

  // 확인 창에 보여줄 바뀌는 권한. 예: "재무: 등록권한 추가, 삭제권한 해제"
  function changes(before: Perms, after: Perms): string[] {
    return AREAS.flatMap(([area, areaName]) => {
      const list = OPS.flatMap(([op, opName]) => {
        const had = !!before[area]?.includes(op);
        const has = !!after[area]?.includes(op);
        return had === has ? [] : [`${opName} ${has ? "추가" : "해제"}`];
      });
      return list.length ? [`${areaName}: ${list.join(", ")}`] : [];
    });
  }

  async function save(role: Role) {
    const agreed = await confirm({
      title: `"${role.h_role_nm}" 그룹의 권한을 저장할까요?`, details: changes(role.perms, drafts[role.h_role_idx]!),
      warning: role.user_count ? `이 그룹을 가진 사용자 ${role.user_count}명에게 바로 적용됩니다.` : undefined, okText: "저장",
    });
    if (!agreed) return;
    run(async () => {
      await api(`/hrm/perm/roles/${role.h_role_idx}/perms`, { method: "PUT", body: JSON.stringify({ perms: drafts[role.h_role_idx] }) });
      setDraft(role.h_role_idx, undefined);
      return `저장했습니다. 이 그룹을 가진 사용자 ${role.user_count}명에게 적용됩니다.`;
    });
  }

  const canCreate = funcs?.includes("CREATE") ?? false;
  const canUpdate = funcs?.includes("UPDATE") ?? false;
  const unsaved = current ? isUnsaved(current) : false;

  return (
    <PageShell
      menus={menus} allowed={funcs !== undefined} error={error}
      title="업무권한관리" note="권한 그룹을 고르고, 그 그룹이 할 수 있는 작업을 체크한 뒤 저장합니다."
      module="HRM"
      context={"업무권한관리" + (current ? ` · ${current.h_role_nm} 그룹` : "")}
    >
      <section className="panel">
        <h2>권한 그룹</h2>
        <div className="chips" role="group" aria-label="권한 그룹">
          {roles.map((r) => (
            <button key={r.h_role_idx} type="button" aria-pressed={r === current} onClick={() => pick(r.h_role_idx)}>
              {r.h_role_nm}{isUnsaved(r) && " (저장 전)"}
            </button>
          ))}
          {canCreate && <button type="button" className="add" disabled={busy} onClick={addRole}>+ 새 그룹</button>}
        </div>
      </section>

      {!current ? <StatusMessage message={{ ...message, text: message.text || "아직 권한 그룹이 없어요. + 새 그룹을 눌러 만들어 주세요." }} /> : (
        <section className="panel">
          <header>
            {/* key: 그룹이나 이름이 바뀌면 입력칸을 새로 만들어 defaultValue 를 다시 넣는다 */}
            <input
              key={`${current.h_role_idx}:${current.h_role_nm}`} type="text" className="role-name" maxLength={50}
              aria-label="그룹 이름" defaultValue={current.h_role_nm} disabled={!canUpdate}
              onBlur={(e) => rename(current, e.currentTarget)}
              // preventDefault: 막지 않으면 같은 Enter 가 확인 창의 취소 버튼까지 눌러 창이 바로 닫힌다
              onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); e.currentTarget.blur(); } }}
            />
            <span className="actions">
              <button type="button" className="danger" disabled={busy || !canUpdate} onClick={() => remove(current)}>삭제</button>
              <button type="button" className="plain" disabled={busy || !unsaved} onClick={() => { setDraft(current.h_role_idx, undefined); setMessage({ text: "마지막으로 저장한 상태로 되돌렸습니다." }); }}>되돌리기</button>
              <button type="button" disabled={busy || !unsaved} onClick={() => save(current)}>저장</button>
            </span>
          </header>
          <PermGrid
            perms={drafts[current.h_role_idx] ?? current.perms} disabled={busy || !canUpdate}
            onChange={(next) => { setDraft(current.h_role_idx, next); setMessage({ text: samePerms(next, current.perms) ? "" : "저장하지 않은 변경이 있습니다." }); }}
          />
          <p className="hint">등록·변경·삭제·처리권한을 켜면 조회권한도 함께 켜지고, 조회권한을 끄면 모두 꺼집니다.</p>
          <StatusMessage message={message} />
        </section>
      )}
      {dialog}
    </PageShell>
  );
}
