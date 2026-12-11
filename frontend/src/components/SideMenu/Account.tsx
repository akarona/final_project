// 사이드메뉴 아래쪽의 로그인 계정 정보 카드
import { Me } from "@/lib/api";
import { deptName, positionName } from "@/lib/org";
import styles from "./SideMenu.module.css";

export default function Account({ me }: { me: Me }) {
  const name = deptName(me.h_dept_cd);
  const dept = name ? `${name}팀` : "부서 없음";
  const position = positionName(me.h_user_lead_yn);
  return (
    // title: 메뉴가 접혀 있을 때 마우스를 올리면 계정 정보가 보인다
    <section className={styles.account} aria-label="로그인 계정 정보" title={`${me.h_user_nm} · ${dept} ${position} (${me.h_user_id})`}>
      <div className={styles.who}>
        {/* 아바타: 이름의 첫 글자 */}
        <span className={styles.avatar} aria-hidden="true">{me.h_user_nm.slice(0, 1)}</span>
        <div><b>{me.h_user_nm}</b><small>{dept} · {position}</small></div>
      </div>
      <dl>
        <div><dt>아이디</dt><dd>{me.h_user_id}</dd></div>
        <div><dt>권한</dt><dd>{me.is_admin ? "권한 관리 가능" : "일반"}</dd></div>
      </dl>
    </section>
  );
}
