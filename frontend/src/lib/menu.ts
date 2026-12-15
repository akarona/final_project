// 메뉴 트리에서 쓰는 함수
import { MenuNode } from "./api";

// 트리 어딘가에서 해당 메뉴를 찾는다. 없으면(권한이 없으면) undefined
// 재귀: 하위 메뉴(children)도 같은 방법으로 찾는다
export function findMenu(nodes: MenuNode[], code: number): MenuNode | undefined {
  for (const n of nodes) {
    const found = n.h_menu_cd === code ? n : findMenu(n.children, code);
    if (found) return found;
  }
}
