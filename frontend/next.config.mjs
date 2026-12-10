/** @type {import('next').NextConfig} */
const backend = process.env.BACKEND_URL || "http://127.0.0.1:8000";

const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  experimental: {
    // Keep SSR payloads small and fast (NFR: FCP < 1.2s).
    optimizePackageImports: ["lucide-react"],
  },
  async rewrites() {
    return [
      // Server-side proxy for the FastAPI service. The browser only ever talks
      // to this origin, which also keeps the admin token off the client.
      { source: "/engine/:path*", destination: `${backend}/api/v1/:path*` },
      { source: "/api-docs", destination: `${backend}/api/docs` },
      { source: "/openapi.json", destination: `${backend}/api/openapi.json` },
    ];
  },
};

export default nextConfig;
