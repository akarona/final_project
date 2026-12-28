// 업무 화면의 공통 불러오기: 내 메뉴(권한 확인용)와 화면 데이터
import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, MenuNode } from "@/lib/api";
import { explainError } from "@/lib/session";

export const fetchMenus = () => api<MenuNode[]>("/hrm/perm/menus");

// load: 화면 데이터를 읽어 저장하고 메뉴를 돌려준다. 바뀌지 않는 함수여야 한다 (컴포넌트 밖 함수 또는 useCallback)
export function usePageData(load: () => Promise<MenuNode[]>) {
  const router = useRouter();
  const [menus, setMenus] = useState<MenuNode[] | null>(null);   // null = 아직 불러오기 전
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    setError("");
    try {
      setMenus(await load());
    } catch (e) {
      setError(await explainError(e, router));
    }
  }, [load, router]);

  // 화면이 처음 나타날 때 한 번 불러온다
  useEffect(() => { reload(); }, [reload]);

  return { menus, error, reload };
}
