import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Statik dışa aktarım: sayfa tamamen client-side ('use client', doğrudan
  // fetch ile backend'e bağlanıyor), sunucu tarafı render/API route yok —
  // bu yüzden Node sunucusu gerekmeden Render'ın ücretsiz Static Site
  // barındırmasında (spin-down derdi olmadan) yayınlanabilir.
  output: "export",
};

export default nextConfig;
