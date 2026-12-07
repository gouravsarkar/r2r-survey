import os from "node:os";

/** @type {import('next').NextConfig} */
const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

// This PC's own network addresses (e.g. 192.168.1.46), read at start-up so it keeps
// working if the router hands out a new one. Lets phones on the same Wi-Fi use the
// dev server; without it Next.js may block the page's scripts and buttons stop working.
const lanAddresses = Object.values(os.networkInterfaces())
  .flat()
  .filter((a) => a && a.family === "IPv4" && !a.internal)
  .map((a) => a.address);

const nextConfig = {
  allowedDevOrigins: lanAddresses,

  // Browser calls /api/* on the Next.js origin; Next forwards them to FastAPI.
  // This avoids CORS and keeps the backend address out of the browser.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }];
  },
};

export default nextConfig;
