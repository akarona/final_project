import type { NextConfig } from "next";

// 브라우저는 /api/* 로 요청 → Next 가 백엔드(FastAPI)로 전달 (쿠키가 같은 출처로 유지됨)
const BACKEND = process.env.BACKEND_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    // :path* 는 뒤에 붙는 경로 전체. 예: /api/auth/me → 백엔드의 /auth/me
    return [{ source: "/api/:path*", destination: `${BACKEND}/:path*` }];
  },
};

export default nextConfig;
