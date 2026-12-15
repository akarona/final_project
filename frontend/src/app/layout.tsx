import type { Metadata } from "next";
import "./globals.css";

// 브라우저 탭에 보이는 제목
export const metadata: Metadata = { title: "GenERP" };

// 모든 페이지를 감싸는 공통 틀. children 자리에 각 페이지 내용이 들어간다
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
