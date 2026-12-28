import { Perms } from "@/lib/api";

// 권한 화면에서 쓰는 고정 목록. 코드 값은 백엔드(DB)와 같아야 한다

// 업무권한 6가지: [업무코드, 이름]
export const AREAS = [[1, "시스템"], [2, "재무"], [3, "영업"], [4, "재고"], [5, "회계"], [6, "협력사"]] as const;

// 작업 5가지: [백엔드 작업 이름, 화면에 보이는 이름]
export const OPS = [
  ["VIEW", "조회권한"], ["CREATE", "등록권한"], ["UPDATE", "변경권한"], ["DELETE", "삭제권한"], ["PROCESS", "처리권한"],
] as const;

// 체크표의 줄: 업무마다 바로 아래에 서브권한(조회 전용, 업무코드 + 10)이 하나씩 붙는다
export const ROWS = AREAS.flatMap(([code, name]) => [
  { code: code as number, name: name as string, label: `${name}업무관리권한`, sub: false },
  { code: code + 10, name: `${name} 서브`, label: `${name}업무서브권한`, sub: true },
]);

// 확인 창에 보여줄 바뀌는 권한. 예: "재무: 등록권한 추가, 삭제권한 해제"
export function permChanges(before: Perms, after: Perms): string[] {
  return ROWS.flatMap(({ code: area, name: areaName }) => {
    const list = OPS.flatMap(([op, opName]) => {
      const had = !!before[area]?.includes(op);
      const has = !!after[area]?.includes(op);
      return had === has ? [] : [`${opName} ${has ? "추가" : "해제"}`];
    });
    return list.length ? [`${areaName}: ${list.join(", ")}`] : [];
  });
}

// 두 권한이 같은지: 바뀌는 칸이 하나도 없으면 같다
export const samePerms = (a: Perms, b: Perms) => permChanges(a, b).length === 0;
