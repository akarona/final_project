"use client";

// 업무권한관리 화면 (시안: ERP_PERM_screen.html)
// 권한 묶음을 고르고, 그 묶음이 할 수 있는 작업을 체크한 뒤 저장한다
import { useState } from "react";
import { api, Perms, Role } from "@/lib/api";
import { usePermData } from "./usePermData";
import { AREAS, MENU_ROLES, OPS } from "./constants";
import PageShell from "@/components/PageShell";
import PermGrid from "./_components/PermGrid";

// 저장 전 변경 내용 { 묶음번호: 권한 }. 다른 화면에 다녀와도 남도록 컴포넌트 밖에도 기억한다
let keptDrafts: Record<number, Perms> = {};

// 두 권한이 같은지: 모든 칸을 하나씩 비교
function samePerms(a: Perms, b: Perms): boolean {
  return AREAS.every(([area]) => OPS.every(([op]) => !!a[area]?.includes(op) === !!b[area]?.includes(op)));
}

export default function PermRolesPage() {
  const { menus, funcs, roles, current, pick, run, busy, message, setMessage, error } = usePermData(MENU_ROLES);
  const [drafts, setDrafts] = useState(keptDrafts);

  // draft 가 undefined 면 그 묶음의 저장 전 내용을 버린다
  function setDraft(id: number, draft: Perms | undefined) {
    const next = { ...drafts };
    if (draft) next[id] = draft;
    else delete next[id];
    keptDrafts = next;
    setDrafts(next);
  }

  const isUnsaved = (r: Role) => drafts[r.h_role_idx] !== undefined && !samePerms(drafts[r.h_role_idx], r.perms);

  // "새 묶음 1", "새 묶음 2" … 중에서 아직 없는 이름으로 만든다
  function addRole() {
    let n = 1;
    while (roles.some((r) => r.h_role_nm === `새 묶음 ${n}`)) n++;
    run(async () => {
      const made = await api<Role>("/hrm/perm/roles", { method: "POST", body: JSON.stringify({ h_role_nm: `새 묶음 ${n}` }) });
      pick(made.h_role_idx);
      return "새 묶음을 만들었습니다. 이름을 정하고 권한을 체크해 주세요.";
    });
  }

  // 이름 칸에서 벗어나거나 Enter 를 누르면 저장. 실패하면 원래 이름으로 되돌린다
  async function rename(role: Role, input: HTMLInputElement) {
    const name = input.value.trim();
    if (name === role.h_role_nm) return;
    if (!name) {
      input.value = role.h_role_nm;
      setMessage({ text: "묶음 이름을 입력해 주세요.", bad: true });
      return;
    }
    const ok = await run(async () => {
      await api(`/hrm/perm/roles/${role.h_role_idx}`, { method: "PATCH", body: JSON.stringify({ h_role_nm: name }) });
      return "이름을 바꿨습니다.";
    });
    if (!ok) input.value = role.h_role_nm;
  }

  function remove(role: Role) {
    if (role.user_count > 0) {
      setMessage({ text: `이 묶음을 가진 사용자가 ${role.user_count}명이라 삭제할 수 없습니다. 업무권한사용자관리에서 먼저 빼 주세요.`, bad: true });
      return;
    }
    run(async () => {
      await api(`/hrm/perm/roles/${role.h_role_idx}`, { method: "DELETE" });
      setDraft(role.h_role_idx, undefined);
      pick(null);
      return `"${role.h_role_nm}" 묶음을 삭제했습니다.`;
    });
  }

  function save(role: Role) {
    run(async () => {
      await api(`/hrm/perm/roles/${role.h_role_idx}/perms`, { method: "PUT", body: JSON.stringify({ perms: drafts[role.h_role_idx] }) });
      setDraft(role.h_role_idx, undefined);
      return `저장했습니다. 이 묶음을 가진 사용자 ${role.user_count}명에게 적용됩니다.`;
    });
  }

  const canCreate = funcs?.includes("CREATE") ?? false;
  const canUpdate = funcs?.includes("UPDATE") ?? false;
  const unsaved = current ? isUnsaved(current) : false;

  return (
    <PageShell
      menus={menus} allowed={funcs !== undefined} error={error}
      title="업무권한관리" note="권한 묶음을 고르고, 그 묶음이 할 수 있는 작업을 체크한 뒤 저장합니다."
      context={"업무권한관리" + (current ? ` · ${current.h_role_nm} 묶음` : "")}
    >
      <section className="panel">
        <h2>권한 묶음</h2>
        <div className="chips" role="group" aria-label="권한 묶음">
          {roles.map((r) => (
            <button key={r.h_role_idx} type="button" aria-pressed={r === current} onClick={() => pick(r.h_role_idx)}>
              {r.h_role_nm}{isUnsaved(r) && " (저장 전)"}
            </button>
          ))}
          {canCreate && <button type="button" className="add" disabled={busy} onClick={addRole}>+ 새 묶음</button>}
        </div>
      </section>

      {!current ? <p className={message.bad ? "msg bad" : "msg"} role="status">{message.text || "아직 권한 묶음이 없어요. + 새 묶음을 눌러 만들어 주세요."}</p> : (
        <section className="panel">
          <header>
            {/* key: 묶음이나 이름이 바뀌면 입력칸을 새로 만들어 defaultValue 를 다시 넣는다 */}
            <input
              key={`${current.h_role_idx}:${current.h_role_nm}`} type="text" className="role-name" maxLength={50}
              aria-label="묶음 이름" defaultValue={current.h_role_nm} disabled={!canUpdate}
              onBlur={(e) => rename(current, e.currentTarget)}
              onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }}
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
          {message.text && <p className={message.bad ? "msg bad" : "msg"} role="status">{message.text}</p>}
        </section>
      )}
    </PageShell>
  );
}
