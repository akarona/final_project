"use client";

// 업무권한사용자관리 화면 (시안: ERP_PERM_screen.html)
// 권한 그룹을 고른 뒤 사용자를 추가하거나 삭제한다. 한 사람은 그룹을 하나만 가진다
import { useState } from "react";
import { api, Role, User } from "@/lib/api";
import { deptName, positionName, RETIRED } from "@/lib/org";
import { usePermData } from "../usePermData";
import { AREAS } from "../constants";
import { MENU } from "@/lib/menu";
import PageShell from "@/components/PageShell";
import StatusMessage from "@/components/StatusMessage";
import { useConfirm } from "@/components/ConfirmDialog";
import UserTable from "../_components/UserTable";

// 그룹이 할 수 있는 업무 이름 (조회권한이 있는 업무)
function areasOf(role: Role): string {
  const names = AREAS.filter(([area]) => role.perms[area]?.includes("VIEW")).map(([, name]) => name);
  return names.join(", ") || "없음";
}

// 검색용: 공백을 없애고 소문자로
const plain = (text: string) => text.replace(/\s/g, "").toLowerCase();

export default function PermUsersPage() {
  const { menus, funcs, roles, users, me, current, pick, run, busy, message, error } = usePermData(MENU.PERM_USERS);
  const [checked, setChecked] = useState<Set<number>>(new Set());
  const [search, setSearch] = useState("");
  const { confirm, dialog } = useConfirm();

  // 팀장급은 보기만 가능하다 (바꾸는 것은 전산팀장)
  const canEdit = funcs?.includes("UPDATE") ?? false;

  const roleName = (u: User) => roles.find((r) => r.h_role_idx === u.h_role_idx)?.h_role_nm ?? "없음";
  const inside = current ? users.filter((u) => u.h_role_idx === current.h_role_idx) : [];
  // 추가할 수 있는 사람: 이 그룹이 아니고 퇴직하지 않은 사람
  const outside = current ? users.filter((u) => u.h_role_idx !== current.h_role_idx && u.h_user_stat !== RETIRED) : [];
  const word = plain(search);
  const found = outside.filter((u) =>
    [u.h_user_nm, u.h_user_id, deptName(u.h_dept_cd) ?? "", positionName(u.h_user_lead_yn), roleName(u)]
      .some((v) => plain(v).includes(word)));

  const toRemove = inside.filter((u) => checked.has(u.h_user_idx));
  const toAdd = outside.filter((u) => checked.has(u.h_user_idx));

  function select(id: number) {
    pick(id);
    setChecked(new Set());
    setSearch("");
  }

  // add 가 true 면 추가, false 면 삭제
  async function change(role: Role, targets: User[], add: boolean) {
    const ids = targets.map((u) => u.h_user_idx);
    const names = targets.map((u) => u.h_user_nm).join(", ");
    const moving = add && targets.some((u) => u.h_role_idx !== null);
    const agreed = await confirm({
      title: `"${role.h_role_nm}" 그룹${add ? `에 ${targets.length}명을 추가할까요?` : `에서 ${targets.length}명을 삭제할까요?`}`,
      details: targets.map((u) => `${u.h_user_nm}(${u.h_user_id})` + (add && u.h_role_idx !== null ? ` — 지금 그룹: ${roleName(u)}` : "")),
      warning: !add ? "삭제하면 이 그룹의 권한을 쓸 수 없게 됩니다." : moving ? "이미 그룹이 있는 사람은 이전 그룹에서 옮겨집니다." : undefined,
      okText: add ? "추가" : "삭제", danger: !add,
    });
    if (!agreed) return;
    run(async () => {
      const result = await api<{ changed: number; moved: number }>(
        `/hrm/perm/roles/${role.h_role_idx}/users${add ? "" : "/remove"}`,
        { method: "POST", body: JSON.stringify({ user_ids: ids }) });
      // 처리한 사람은 체크를 푼다
      setChecked((now) => new Set([...now].filter((id) => !ids.includes(id))));
      const moved = result.moved ? ` (${result.moved}명은 이전 그룹에서 옮겨졌습니다.)` : "";
      return `${names}을(를) "${role.h_role_nm}" 그룹${add ? "에 추가했습니다." : "에서 삭제했습니다."}${moved}`;
    });
  }

  const checkedNames = users.filter((u) => checked.has(u.h_user_idx)).map((u) => u.h_user_nm);
  const context = "업무권한사용자관리" + (current ? ` · ${current.h_role_nm} 그룹` : "")
    + (checkedNames.length ? ` · 체크: ${checkedNames.join(", ")}` : "");

  return (
    <PageShell
      menus={menus} allowed={funcs !== undefined} error={error}
      title="업무권한사용자관리" note="권한 그룹을 고른 뒤, 사용자를 추가하거나 삭제합니다. 한 사람은 그룹을 하나만 가집니다."
      module="HRM"
      context={context}
    >
      <section className="panel">
        <h2>권한 그룹 목록</h2>
        {roles.length === 0 ? <p>아직 권한 그룹이 없어요. 업무권한관리에서 먼저 만들어 주세요.</p> : (
          <div className="scroll">
            <table>
              <thead><tr><th>권한 그룹</th><th>할 수 있는 업무</th><th>사용자</th></tr></thead>
              <tbody>
                {roles.map((r) => (
                  <tr key={r.h_role_idx} className={r === current ? "sel clickable" : "clickable"} onClick={() => select(r.h_role_idx)}>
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

      <StatusMessage message={message} />
      {!canEdit && <p className="hint">보기 전용입니다. 권한은 전산팀장만 바꿀 수 있습니다.</p>}

      {current && (
        <>
          <section className="panel">
            <header>
              <h2>추가한 사용자 {inside.length}명</h2>
              <button type="button" className="danger" disabled={busy || toRemove.length === 0} onClick={() => change(current, toRemove, false)}>삭제</button>
            </header>
            <UserTable
              users={inside} emptyText="이 그룹을 가진 사용자가 없습니다."
              checked={checked} onChange={setChecked} myIdx={me?.h_user_idx} disabled={!canEdit}
            />
          </section>

          <section className="panel">
            <header>
              <h2>추가해야 할 사용자 {outside.length}명</h2>
              {/* 검색에 가려진 사람도 함께 추가되므로 몇 명인지 버튼에 보여준다 */}
              <button type="button" disabled={busy || toAdd.length === 0} onClick={() => change(current, toAdd, true)}>
                {toAdd.length ? `추가 ${toAdd.length}명` : "추가"}
              </button>
            </header>
            <input
              type="search" className="search" autoComplete="off" value={search} onChange={(e) => setSearch(e.target.value)}
              placeholder="이름, 아이디, 부서, 직책, 현재 그룹으로 검색" aria-label="추가해야 할 사용자 검색"
            />
            <UserTable
              users={found} emptyText={outside.length ? "검색 결과가 없습니다." : "모든 사용자에게 추가했습니다."}
              checked={checked} onChange={setChecked} myIdx={me?.h_user_idx} disabled={!canEdit} roleName={roleName}
            />
          </section>
        </>
      )}
      {dialog}
    </PageShell>
  );
}
