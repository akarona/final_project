// 사이드메뉴의 메뉴 목록 (펼친 상태)
import Link from "next/link";
import { MenuNode } from "@/lib/api";
import { MENU } from "@/lib/menu";
import MenuIcon from "./icons";
import styles from "./SideMenu.module.css";

// 화면이 만들어진 메뉴만 { 메뉴코드: 주소 } 로 적는다. 여기 없는 메뉴는 글자만 보인다
const LINKS: Record<number, string> = {
  [MENU.USER_ADD]: "/users/new",
  [MENU.PERM_ROLES]: "/perm",
  [MENU.PERM_USERS]: "/perm/users",
  [MENU.PERM_LOG]: "/perm/log",
};

type Props = {
  nodes: MenuNode[];
  path: string;                       // 지금 보고 있는 주소 (해당 메뉴를 강조)
  closed: number[];                   // 접어 둔 메뉴의 코드
  toggle: (code: number) => void;     // 하위 메뉴를 접거나 펴는 함수
};

// 하위 메뉴가 있으면 자기 자신(MenuList)을 다시 써서 안쪽에 그린다
export default function MenuList({ nodes, path, closed, toggle }: Props) {
  return (
    <ul>
      {nodes.map((n) => {
        // 1) 하위 메뉴가 있는 항목: 누르면 접고 펴는 버튼
        if (n.children.length > 0) {
          const open = !closed.includes(n.h_menu_cd);
          return (
            <li key={n.h_menu_cd}>
              <button type="button" className={styles.item} aria-expanded={open} onClick={() => toggle(n.h_menu_cd)}>
                <MenuIcon code={n.h_menu_cd} />
                <span className={styles.label}>{n.h_menu_nm}</span>
                <span className={styles.chev} aria-hidden="true">›</span>
              </button>
              {open && <MenuList nodes={n.children} path={path} closed={closed} toggle={toggle} />}
            </li>
          );
        }
        // 2) 하위 메뉴가 없는 항목: 주소가 있으면 링크, 없으면 글자
        const href = LINKS[n.h_menu_cd];
        return (
          <li key={n.h_menu_cd}>
            {href
              ? <Link href={href} className={`${styles.item} ${path === href ? styles.on : ""}`}><MenuIcon code={n.h_menu_cd} />{n.h_menu_nm}</Link>
              : <span className={styles.item}><MenuIcon code={n.h_menu_cd} />{n.h_menu_nm}</span>}
          </li>
        );
      })}
    </ul>
  );
}
