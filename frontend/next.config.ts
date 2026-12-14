import type { NextConfig } from "next";

// Builds on Vercel talk to the public demo API unless NEXT_PUBLIC_API_URL says otherwise;
// local and Docker builds keep their own value (or http://localhost:8000, see lib/api.ts).
const DEMO_API_URL = "https://cineagent-api.vercel.app";
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? (process.env.VERCEL ? DEMO_API_URL : undefined);

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  env: apiUrl ? { NEXT_PUBLIC_API_URL: apiUrl } : {},
};

export default nextConfig;
