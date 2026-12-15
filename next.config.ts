import type { NextConfig } from "next";
// Explicit conventional route handling for this independent migration scaffold.
const nextConfig: NextConfig = {
  cacheComponents: false,
  poweredByHeader: false,
  async headers() {
    return [{ source: '/:path*', headers: [
      { key: 'X-Content-Type-Options', value: 'nosniff' },
      { key: 'X-Frame-Options', value: 'DENY' },
      { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
      { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
      { key: 'X-Robots-Tag', value: 'noindex, nofollow' },
    ] }];
  },
  async redirects() {
    return [
      { source: "/highlights", destination: "https://uploads-ssl.webflow.com/64f5d4cc10cb604f0982d896/656368e5c5581e37fe36f895_Relate_Highlights.pdf", permanent: false },
      { source: "/web3", destination: "https://uploads-ssl.webflow.com/64f5d4cc10cb604f0982d896/653f7e93a9b18db2fa86a129_Relate%20Web3.pdf", permanent: false },
    ];
  },
};
export default nextConfig;
