// 백엔드 호출 도우미. /api/* 는 next.config.ts 의 rewrites 로 FastAPI 에 전달된다.

// 백엔드가 오류를 돌려줬을 때 던지는 오류. status 로 종류를 구분한다 (401 로그인 안 됨, 403 권한 없음)
export class ApiError extends Error {
  // public status: this.status 에 저장하는 코드를 줄여 쓴 것
  constructor(public status: number, message: string) {
    super(message);
  }
}

// <T>: 응답 데이터의 타입을 호출하는 쪽에서 정한다. 예: api<Me>("/auth/me")
export async function api<T = void>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`/api${path}`, {
    // 요청에 쿠키를 함께 보낸다
    credentials: "include",
    // ...init: 호출할 때 넘긴 옵션(method, body 등)을 펼쳐서 합친다
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  });
  // res.ok 는 상태 코드가 200번대일 때 true
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new ApiError(res.status, body?.detail ?? "요청에 실패했어요.");
  }
  // 204 는 응답 내용이 없으므로 JSON 변환을 하지 않는다
  return res.status === 204 ? (undefined as T) : res.json();
}

// 백엔드가 돌려주는 데이터의 모양 (백엔드 스키마와 맞춰야 한다)
// 로그인 구분 (직원 / 협력사 / 고객사)
export type LoginType = "EMPLOYEE" | "PARTNER" | "CUSTOMER";

// 로그인한 직원 본인 (GET /auth/me)
export type Me = {
  h_user_idx: number;
  h_user_id: string;
  h_user_nm: string;
  h_user_divi: string | null;
  h_dept_cd: number | null;
  h_user_lead_yn: string;
  is_admin: boolean;
  login_type: LoginType;
};

// 챗봇 (POST /chatbot/ask). module 은 질문한 화면이 속한 모듈
export type ModuleCd = "CRM" | "IMS" | "SRM" | "FMS" | "HRM";
export type ChatAnswer = { answer: string; tools: string[] };

// 왼쪽 메뉴 한 칸. children 에 하위 메뉴가 같은 모양으로 들어 있다
export type MenuNode = {
  h_menu_cd: number;
  h_menu_nm: string;
  funcs: string[];
  children: MenuNode[];
};

// 권한: { 업무코드: [작업 이름] }. 예: { 3: ["VIEW", "CREATE"] }
export type Perms = Record<number, string[]>;

// 권한 그룹 하나 (GET /hrm/perm/roles)
export type Role = {
  h_role_idx: number;
  h_role_nm: string;
  perms: Perms;
  user_count: number;
};

// 직원 한 명 (GET /hrm/user). h_role_idx 는 배정된 권한 그룹 번호 (없으면 null)
export type User = {
  h_user_idx: number;
  h_user_id: string;
  h_user_nm: string;
  h_user_divi: string | null;
  h_user_stat: string | null;
  h_user_type: LoginType;
  h_dept_cd: number | null;
  h_user_lead_yn: string;
  h_role_idx: number | null;
  h_user_regi_dt: string | null;
  h_user_regi_id: string | null;
  h_user_updt_dt: string | null;
  h_user_updt_id: string | null;
};

// 권한 변경 이력 한 줄 (GET /hrm/perm/log)
export type PermLog = {
  h_log_idx: number;
  h_log_type: string;               // ROLE_CREATE / ROLE_RENAME / ROLE_PERMS / ROLE_DELETE / USER_ADD / USER_REMOVE / MANUAL
  h_role_idx: number | null;
  h_role_nm: string | null;
  h_target_id: string | null;       // 직원 추가/삭제일 때 대상 직원
  h_target_nm: string | null;
  h_before: string | null;
  h_after: string | null;
  h_log_regi_dt: string;
  h_log_regi_id: string | null;     // 바꾼 직원
};
