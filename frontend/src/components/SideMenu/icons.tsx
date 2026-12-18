// 메뉴 아이콘 (24x24 선 아이콘). 새 메뉴의 아이콘은 PATHS 에 { 메뉴코드: 그림 } 으로 추가한다
const PATHS: Record<number, React.ReactNode> = {
  // ── 고객·주문 (CRM) ──
  // 대분류: 헤드셋(고객 응대)
  1000: <><path d="M4 14v-2a8 8 0 0 1 16 0v2" /><rect x="3" y="14" width="4" height="6" rx="1.5" /><rect x="17" y="14" width="4" height="6" rx="1.5" /><path d="M19 20c0 1.5-2 2-5 2" /></>,
  // 고객 관리: 명함(고객 정보)
  1001: <><rect x="3" y="5" width="18" height="14" rx="2" /><circle cx="9" cy="11" r="2.2" /><path d="M5.5 16.5a3.5 3.5 0 0 1 7 0M14.5 10h4M14.5 14h3" /></>,
  // 주문 관리: 체크가 있는 주문서
  1002: <><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 4V3h6v1M9 13l2 2 4-4" /></>,

  // ── 재고 (IMS) ──
  // 대분류: 창고
  2000: <><path d="M3 10l9-6 9 6v10H3z" /><path d="M8 20v-6h8v6M8 17h8" /></>,
  // 품목 관리: 상자
  2001: <><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z" /><path d="M4 7.5l8 4.5 8-4.5M12 12v9" /></>,
  // 재고 현황: 막대 그래프
  2002: <path d="M4 20h16M7 20v-7M12 20V6M17 20v-10" />,
  // 판매 출고: 트럭
  2003: <><path d="M2 6h11v10H2zM13 9h4l4 4v3h-8" /><circle cx="6.5" cy="17.5" r="1.8" /><circle cx="16.5" cy="17.5" r="1.8" /></>,

  // ── 구매·협력사 (SRM) ──
  // 대분류: 가게(구매처)
  2010: <><path d="M4 9l1.5-5h13L20 9z" /><path d="M5 9v11h14V9M10 20v-6h4v6" /></>,
  // 협력사 정보: 건물
  2011: <path d="M4 21V5a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v16M14 10h5a1 1 0 0 1 1 1v10M2 21h20M8 8h2M8 12h2M8 16h2" />,
  // 발주 관리: 장바구니
  2012: <><circle cx="9" cy="20" r="1.5" /><circle cx="18" cy="20" r="1.5" /><path d="M2.5 4h3l2.2 11h10.6l2-8H6.2" /></>,
  // 입고 관리: 아래로 들어오는 상자
  2013: <path d="M4 9v10h16V9M3 5h18v4H3zM12 11v5M9.5 13.5L12 16l2.5-2.5" />,
  // 협력사 계정: 열쇠
  2014: <><circle cx="8" cy="15" r="4" /><path d="M11 12l9-9M16 7l2.5 2.5M14 9l2 2" /></>,

  // ── 재무 (FMS) ──
  // 대분류: 원화(₩) 표시
  3000: <><circle cx="12" cy="12" r="9" /><path d="M8.5 8l1.5 8 2-6 2 6 1.5-8M7.5 11h9M7.5 13.5h9" /></>,
  // 판매대금: 지폐(받을 돈)
  3001: <><rect x="3" y="6" width="18" height="12" rx="2" /><circle cx="12" cy="12" r="2.5" /><path d="M6.5 12h.01M17.5 12h.01" /></>,
  // 구매대금: 카드(낼 돈)
  3002: <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3 10h18M7 15h4" /></>,
  // 수익·비용: 오르는 추세선
  3003: <path d="M3 17l6-6 4 4 8-8M15 7h6v6" />,

  // ── 인사관리 ──
  // 대분류: 사람들
  // 사원 정보: 사원증
  4001: <><rect x="5" y="3" width="14" height="18" rx="2" /><circle cx="12" cy="10" r="2.5" /><path d="M8 17a4 4 0 0 1 8 0" /></>,
  // 인사/권한 관리: 사람들
  4000: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.8a3.5 3.5 0 0 1 0 6.4M18 14.5a6.5 6.5 0 0 1 3.5 5.5" /></>,
  // 사용자추가: 사람과 + 표시
  4002: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0M18.5 8v6M15.5 11h6" /></>,
  // 업무권한관리: 조절 막대
  9001: <><path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1" /><circle cx="15" cy="6" r="2" /><circle cx="9" cy="12" r="2" /><circle cx="17" cy="18" r="2" /></>,
  // 업무권한사용자관리: 목록
  9002: <path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01" />,
  // 권한 변경 이력: 시계
  9003: <><path d="M3.5 12a8.5 8.5 0 1 0 2.5-6L3.5 8.5M3.5 4v4.5H8" /><path d="M12 7.5V12l3 2" /></>,
};

// 아이콘을 따로 정하지 않은 메뉴: 문서
const DEFAULT_PATH = <path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6" />;

// 메뉴 코드에 맞는 아이콘을 그린다
// stroke="currentColor": 아이콘 색이 주변 글자색을 따라간다. aria-hidden: 화면 낭독기는 건너뛴다
export default function MenuIcon({ code }: { code: number }) {
  return (
    <svg
      width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ flex: "none" }}
    >
      {PATHS[code] ?? DEFAULT_PATH}
    </svg>
  );
}
