"use client";

// 왼쪽 사이드메뉴: 로고 + 메뉴 목록 + 계정 카드
// 구성: 메뉴 목록 MenuList.tsx / 계정 카드 Account.tsx / 아이콘 icons.tsx / 접힘 상태 useMiniMenu.ts
// 메뉴 항목 자체는 백엔드(/hrm/perm/menus)가 권한에 맞춰 내려주고, 화면 쪽에서 menus 로 넘겨준다
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { api, Me, MenuNode } from "@/lib/api";
import Account from "./Account";
import MenuList from "./MenuList";
import MenuIcon from "./icons";
import { useMiniMenu } from "./useMiniMenu";
import styles from "./SideMenu.module.css";

export default function SideMenu({ menus }: { menus: MenuNode[] }) {
  const path = usePathname();
  const [me, setMe] = useState<Me | null>(null);
  const [mini, fold] = useMiniMenu();
  const [closed, setClosed] = useState<number[]>([]);   // 접어 둔 하위 메뉴의 코드

  useEffect(() => {
    // 계정 정보를 못 받아도 메뉴는 쓸 수 있어야 하므로 실패하면 카드만 숨긴다 (로그인 확인은 각 화면이 한다)
    api<Me>("/auth/me").then(setMe).catch(() => {});
  }, []);

  // 하위 메뉴 펴기: 접어 둔 목록에서 뺀다
  const openGroup = (code: number) => setClosed((list) => list.filter((c) => c !== code));
  // 하위 메뉴 접기/펴기 전환
  const toggle = (code: number) =>
    setClosed((list) => (list.includes(code) ? list.filter((c) => c !== code) : [...list, code]));

  const foldLabel = mini ? "메뉴 펼치기" : "메뉴 접기";

  return (
    <nav className={`${styles.side} ${mini ? styles.mini : ""}`} aria-label="메뉴">
      <div className={styles.brand}>
        {!mini && <Link href="/dashboard" className={styles.logo}>GenERP</Link>}
        <button type="button" className={styles.fold} aria-expanded={!mini} aria-label={foldLabel} title={foldLabel} onClick={() => fold(!mini)}>
          {mini ? "»" : "«"}
        </button>
      </div>

      <div className={styles.menu}>
        {mini ? (
          // 접힌 상태: 대분류의 아이콘만 보인다. 누르면 메뉴를 펼치면서 그 항목을 연다
          <ul>
            {menus.map((n) => (
              <li key={n.h_menu_cd}>
                <button
                  type="button" className={styles.iconButton} title={n.h_menu_nm} aria-label={n.h_menu_nm}
                  onClick={() => { fold(false); openGroup(n.h_menu_cd); }}
                >
                  <MenuIcon code={n.h_menu_cd} />
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <MenuList nodes={menus} path={path} closed={closed} toggle={toggle} />
        )}
      </div>

      {me && <Account me={me} />}
    </nav>
  );
}
