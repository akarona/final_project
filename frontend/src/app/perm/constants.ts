// 권한 화면에서 쓰는 고정 목록. 코드 값은 백엔드(DB)와 같아야 한다

// 업무권한 6가지: [업무코드, 이름]
export const AREAS = [[1, "시스템"], [2, "재무"], [3, "영업"], [4, "재고"], [5, "회계"], [6, "협력사"]] as const;

// 작업 5가지: [백엔드 작업 이름, 화면에 보이는 이름]
export const OPS = [
  ["VIEW", "조회권한"], ["CREATE", "등록권한"], ["UPDATE", "변경권한"], ["DELETE", "삭제권한"], ["PROCESS", "처리권한"],
] as const;

export const MENU_ROLES = 9001;   // 업무권한관리
export const MENU_USERS = 9002;   // 업무권한사용자관리
