// 메뉴 코드와 메뉴 트리에서 쓰는 함수
import { MenuNode } from "./api";

// 화면이 만들어진 메뉴의 코드 (DB 의 hrm_menu.h_menu_cd 와 같다)
export const MENU = {
  USER_ADD: 4002,      // 사용자추가
  PERM_ROLES: 9001,    // 업무권한관리
  PERM_USERS: 9002,    // 업무권한사용자관리
  PERM_LOG: 9003,      // 권한 변경 이력
} as const;

// 트리 어딘가에서 해당 메뉴를 찾는다. 없으면(권한이 없으면) undefined
// 재귀: 하위 메뉴(children)도 같은 방법으로 찾는다
export function findMenu(nodes: MenuNode[], code: number): MenuNode | undefined {
  for (const n of nodes) {
    const found = n.h_menu_cd === code ? n : findMenu(n.children, code);
    if (found) return found;
  }
}

// 그 메뉴에서 내가 쓸 수 있는 기능. 아직 불러오기 전이거나 볼 권한이 없으면 undefined
export function menuFuncs(menus: MenuNode[] | null, code: number): string[] | undefined {
  return menus ? findMenu(menus, code)?.funcs : undefined;
}
