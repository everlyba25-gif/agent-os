import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  devIndicators: false,
  turbopack: {
    root: process.cwd(),
  } as any,
  async rewrites() {
    return [
      {
        source: '/chat',
        destination: '/',
      },
      {
        source: '/chat/:path*',
        destination: '/',
      },
      {
        source: '/teams',
        destination: '/',
      },
      {
        source: '/teams/:path*',
        destination: '/',
      },
      {
        source: '/workflows',
        destination: '/',
      },
      {
        source: '/workflows/:path*',
        destination: '/',
      },
      {
        source: '/spaces',
        destination: '/',
      },
      {
        source: '/spaces/:path*',
        destination: '/',
      },
      {
        source: '/documents',
        destination: '/',
      },
      {
        source: '/documents/:path*',
        destination: '/',
      },
    ];
  },
};

export default nextConfig;
