// 메뉴 아이콘 (24x24 선 아이콘). 새 메뉴의 아이콘은 PATHS 에 { 메뉴코드: 그림 } 으로 추가한다
const PATHS: Record<number, React.ReactNode> = {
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
