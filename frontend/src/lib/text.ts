// 화면 여러 곳에서 쓰는 글자 처리 함수

// 검색용: 공백을 없애고 소문자로
export const plain = (text: string) => text.replace(/\s/g, "").toLowerCase();

// 백엔드의 일시("2026-12-18T09:30:00")를 "2026-12-18 09:30" 으로
export const shortDateTime = (iso: string) => iso.replace("T", " ").slice(0, 16);
