// 사이드메뉴의 접힘(mini) 상태. 브라우저에 저장해서 다음에 열어도 유지한다
import { useEffect, useState } from "react";

const STORAGE_KEY = "generp-side";   // 브라우저 저장소(localStorage)에 기억해 두는 이름

// 돌려주는 값: [접혀 있는지, 접힘 상태를 바꾸는 함수]
export function useMiniMenu() {
  const [mini, setMini] = useState(false);

  // localStorage 는 브라우저에만 있으므로 화면이 나타난 뒤(useEffect)에 읽는다
  useEffect(() => {
    // 저장해 둔 상태가 없으면 좁은 화면에서만 접어 둔다. 저장소를 못 쓰는 환경이면 기억하지 않는다
    let saved: string | null = null;
    try { saved = localStorage.getItem(STORAGE_KEY); } catch {}
    setMini(saved ? saved === "mini" : window.matchMedia("(max-width:900px)").matches);
  }, []);

  function fold(next: boolean) {
    setMini(next);
    try { localStorage.setItem(STORAGE_KEY, next ? "mini" : "full"); } catch {}
  }

  // as const: [값, 함수] 순서와 타입을 그대로 유지
  return [mini, fold] as const;
}
