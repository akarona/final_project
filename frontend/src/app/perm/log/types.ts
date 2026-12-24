// 이력 구분 이름 (백엔드 hrm_perm_log.h_log_type 값과 같다)
export const TYPES: Record<string, string> = {
  ROLE_CREATE: "그룹 만들기", ROLE_RENAME: "이름 변경", ROLE_PERMS: "권한 변경", ROLE_DELETE: "그룹 삭제",
  USER_ADD: "사용자 추가", USER_REMOVE: "사용자 삭제", MANUAL: "수동 입력",
};
