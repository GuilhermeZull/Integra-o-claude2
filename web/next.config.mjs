/** @type {import('next').NextConfig} */
const API = process.env.API_URL || "http://127.0.0.1:8000";

// STATIC_EXPORT=1: gera HTML estático servido pela própria API (deploy em um único serviço)
export default process.env.STATIC_EXPORT === "1"
  ? { output: "export" }
  : {
      async rewrites() {
        return [
          { source: "/api/:path*", destination: `${API}/api/:path*` },
          { source: "/outputs/:path*", destination: `${API}/outputs/:path*` },
        ];
      },
    };
