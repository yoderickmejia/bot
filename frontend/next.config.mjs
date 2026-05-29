/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  reactStrictMode: true,
  poweredByHeader: false,

  // Proxy /api/* al backend en desarrollo para que el frontend y el backend
  // compartan origen (localhost:3000) y la cookie httpOnly se setee correctamente.
  // En producción esto lo maneja nginx Ingress; este rewrite no se aplica.
  async rewrites() {
    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000';
    return [
      {
        source: '/api/:path*',
        destination: `${backendUrl}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
