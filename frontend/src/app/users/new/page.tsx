"use client";

// 사용자추가 화면: 위에서 새 직원 계정을 등록하고, 아래에서 사용자 목록을 본다
// (등록은 전산팀장 전용. 실제 검사는 백엔드가 한다)
import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import PageShell from "@/components/PageShell";
import { api, MenuNode, User } from "@/lib/api";
import { findMenu, MENU } from "@/lib/menu";
import { deptName, DEPTS, positionName, USER_TYPES, userTypeName } from "@/lib/org";
import { explainError } from "@/lib/session";
import StatusMessage, { Message } from "@/components/StatusMessage";
import UserList from "./_components/UserList";
import { useConfirm } from "@/components/ConfirmDialog";

// 입력값 검사. 문제가 있으면 안내 문구, 없으면 빈 문자열
function checkForm(name: string, id: string, password: string, confirm: string): string {
  if (!id || !name) return "아이디와 이름을 입력해 주세요.";
  if (password.length < 4) return "비밀번호는 4자 이상이어야 합니다.";
  // 백엔드의 비밀번호 저장 방식(bcrypt)은 72바이트까지만 받는다. 한글은 글자당 3바이트
  if (new TextEncoder().encode(password).length > 72) return "비밀번호가 너무 깁니다. (영문 72자, 한글 24자 이내)";
  if (password !== confirm) return "비밀번호가 서로 다릅니다.";
  return "";
}

export default function UserAddPage() {
  const router = useRouter();
  const [menus, setMenus] = useState<MenuNode[] | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState<Message>({ text: "" });
  const [busy, setBusy] = useState(false);     // 저장 중에는 버튼을 막는다 (두 번 등록 방지)
  const { confirm, dialog } = useConfirm();

  useEffect(() => {
    // 메뉴(권한 확인용)와 사용자 목록을 동시에 불러온다
    Promise.all([api<MenuNode[]>("/hrm/perm/menus"), api<User[]>("/hrm/user")])
      .then(([menu, list]) => { setUsers(list); setMenus(menu); })
      .catch(async (e) => setError(await explainError(e, router)));
  }, [router]);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();                        // 폼 제출 때 페이지가 새로 고쳐지지 않게
    const form = e.currentTarget;
    const data = new FormData(form);           // 입력칸의 값을 name 으로 꺼낸다
    const value = (key: string) => String(data.get(key) ?? "");
    const id = value("id").trim();
    const name = value("name").trim();

    const problem = checkForm(name, id, value("password"), value("confirm"));
    if (problem) {
      setMessage({ text: problem, bad: true });
      return;
    }
    // 비밀번호는 확인 창에 보여주지 않는다
    const agreed = await confirm({
      title: "사용자를 등록할까요?",
      details: [`아이디: ${id}`, `이름: ${name}`, `부서: ${deptName(Number(value("dept")))}`, `직책: ${positionName(data.get("lead") ? "Y" : "N")}`, `계정 유형: ${userTypeName(value("type"))}`],
      okText: "등록",
    });
    if (!agreed) return;
    setBusy(true);
    setMessage({ text: "" });
    try {
      const made = await api<User>("/hrm/user", {
        method: "POST",
        body: JSON.stringify({
          h_user_id: id,
          h_user_nm: name,
          password: value("password"),
          h_dept_cd: Number(value("dept")),
          h_user_lead_yn: data.get("lead") ? "Y" : "N",
          h_user_type: value("type"),
        }),
      });
      form.reset();                            // 이어서 다음 사람을 입력할 수 있게 비운다
      setUsers((list) => [...list, made]);     // 아래 목록에 바로 보이게
      setMessage({ text: `${made.h_user_nm}(${made.h_user_id}) 사용자를 추가했습니다.` });
    } catch (err) {
      // 아이디 중복(409) 등은 백엔드가 보낸 문구를 그대로 보여준다
      setMessage({ text: await explainError(err, router), bad: true });
    } finally {
      setBusy(false);
    }
  }

  const canCreate = menus ? findMenu(menus, MENU.USER_ADD)?.funcs.includes("CREATE") ?? false : false;

  return (
    <PageShell
      menus={menus} allowed={canCreate} error={error}
      title="사용자추가" note="새 직원의 계정을 만듭니다. 업무 권한은 만든 뒤에 업무권한사용자관리에서 줍니다."
      module="HRM"
      context="사용자추가"
    >
      <form className="panel user-form" onSubmit={submit} noValidate>
        <h2>사용자 정보 입력</h2>
        <div className="fields">
          <label>아이디<input type="text" name="id" maxLength={100} autoComplete="off" /></label>
          <label>이름<input type="text" name="name" maxLength={30} autoComplete="off" /></label>
          <label>부서
            <select name="dept" defaultValue={DEPTS[0][0]}>
              {DEPTS.map(([cd, name]) => <option key={cd} value={cd}>{name}</option>)}
            </select>
          </label>
          <label>계정 유형
            <select name="type" defaultValue="EMPLOYEE">
              {USER_TYPES.map(([cd, label]) => <option key={cd} value={cd}>{label}</option>)}
            </select>
          </label>
          <label>비밀번호<input type="password" name="password" autoComplete="new-password" placeholder="4자 이상" /></label>
          <label>비밀번호 확인<input type="password" name="confirm" autoComplete="new-password" /></label>
          <label className="check"><input type="checkbox" name="lead" /> 팀장</label>
        </div>

        <StatusMessage message={message} />
        <div className="actions">
          <Link href="/perm/users">업무권한사용자관리로 이동</Link>
          <button type="submit" disabled={busy}>{busy ? "저장 중..." : "추가"}</button>
        </div>
      </form>

      <UserList users={users} />
      {dialog}
    </PageShell>
  );
}
