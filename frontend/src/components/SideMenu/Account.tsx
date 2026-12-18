"use client";

// 사이드메뉴 아래쪽의 로그인 계정 정보 카드 (맨 아래에 로그아웃 버튼)
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Me } from "@/lib/api";
import { deptName, positionName } from "@/lib/org";
import { leaveExpiredSession } from "@/lib/session";
import styles from "./SideMenu.module.css";

export default function Account({ me }: { me: Me }) {
  const router = useRouter();
  const [leaving, setLeaving] = useState(false);   // 누른 뒤 이동하는 동안 다시 누르지 않게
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
      {/* 서버 세션과 쿠키를 지운 뒤 로그인 화면으로 간다. 접힌 메뉴에서는 아이콘만 보인다 */}
      <button
        type="button" className={styles.logout} disabled={leaving} title="로그아웃" aria-label="로그아웃"
        onClick={() => { setLeaving(true); leaveExpiredSession(router); }}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M9 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h3M16 8l4 4-4 4M20 12H9" />
        </svg>
        <span>{leaving ? "로그아웃 중..." : "로그아웃"}</span>
      </button>
    </section>
  );
}
