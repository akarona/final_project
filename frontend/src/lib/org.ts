// 조직 정보: 부서 코드와 직책 이름. 여러 화면이 같이 쓴다
// 부서 코드는 DB 의 h_dept_cd 값과 같다

// [부서코드, 부서이름] 목록. 화면에는 이 순서대로 나온다
// as const: 값을 바꿀 수 없는 고정 목록이라는 표시
export const DEPTS = [[10, "영업"], [20, "구매"], [30, "재무"], [40, "관리"], [90, "전산"]] as const;

// 부서코드 → 이름. 목록에 없는 코드면 undefined
export function deptName(code: number | null): string | undefined {
  return DEPTS.find(([cd]) => cd === code)?.[1];
}

// [계정유형 코드, 이름]. 로그인 화면의 구분과 같은 값 (백엔드 UserType 과 같다)
export const USER_TYPES = [["EMPLOYEE", "직원"], ["PARTNER", "협력사"], ["CUSTOMER", "고객사"]] as const;

export function userTypeName(code: string): string {
  return USER_TYPES.find(([cd]) => cd === code)?.[1] ?? code;
}

// 퇴직한 직원의 h_user_stat 값 (백엔드 hrm_user_service.py 의 RETIRED 와 같다)
export const RETIRED = "퇴직";

// 직책 이름. h_user_lead_yn 이 "Y" 면 팀장
export function positionName(leadYn: string): string {
  return leadYn === "Y" ? "팀장" : "사원";
}
