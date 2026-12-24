// 새 직원 계정 입력 폼 (확인 창 승인 후 저장)
import { FormEvent } from "react";
import Link from "next/link";
import { api, User } from "@/lib/api";
import { deptName, DEPTS, positionName, USER_TYPES, userTypeName } from "@/lib/org";
import StatusMessage from "@/components/StatusMessage";
import { useConfirm } from "@/components/ConfirmDialog";
import { useAction } from "@/hooks/useAction";

// 입력값 검사. 문제가 있으면 안내 문구, 없으면 빈 문자열
function checkForm(name: string, id: string, password: string, confirm: string): string {
  if (!id || !name) return "아이디와 이름을 입력해 주세요.";
  if (password.length < 4) return "비밀번호는 4자 이상이어야 합니다.";
  // 백엔드의 비밀번호 저장 방식(bcrypt)은 72바이트까지만 받는다. 한글은 글자당 3바이트
  if (new TextEncoder().encode(password).length > 72) return "비밀번호가 너무 깁니다. (영문 72자, 한글 24자 이내)";
  if (password !== confirm) return "비밀번호가 서로 다릅니다.";
  return "";
}

export default function UserForm({ onAdded }: { onAdded: (user: User) => void }) {
  const { busy, message, setMessage, run } = useAction();
  const { confirm, dialog } = useConfirm();

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();                        // 폼 제출 때 페이지가 새로 고쳐지지 않게
    const form = e.currentTarget;
    const data = new FormData(form);           // 입력칸의 값을 name 으로 꺼낸다
    const value = (key: string) => String(data.get(key) ?? "");
    // 확인 창에 보여주는 값과 저장하는 값이 같도록 한 번만 만든다
    const input = {
      h_user_id: value("id").trim(),
      h_user_nm: value("name").trim(),
      password: value("password"),
      h_dept_cd: Number(value("dept")),
      h_user_lead_yn: data.get("lead") ? "Y" : "N",
      h_user_type: value("type"),
    };

    const problem = checkForm(input.h_user_nm, input.h_user_id, input.password, value("confirm"));
    if (problem) {
      setMessage({ text: problem, bad: true });
      return;
    }
    // 비밀번호는 확인 창에 보여주지 않는다
    const agreed = await confirm({
      title: "사용자를 등록할까요?",
      details: [`아이디: ${input.h_user_id}`, `이름: ${input.h_user_nm}`, `부서: ${deptName(input.h_dept_cd)}`,
        `직책: ${positionName(input.h_user_lead_yn)}`, `계정 유형: ${userTypeName(input.h_user_type)}`],
      okText: "등록",
    });
    if (!agreed) return;
    setMessage({ text: "" });
    run(async () => {
      const made = await api<User>("/hrm/user", { method: "POST", body: JSON.stringify(input) });
      form.reset();                            // 이어서 다음 사람을 입력할 수 있게 비운다
      onAdded(made);
      return `${made.h_user_nm}(${made.h_user_id}) 사용자를 추가했습니다.`;
    });
  }

  return (
    <>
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
      {dialog}
    </>
  );
}
