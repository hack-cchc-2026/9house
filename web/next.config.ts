import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  // Los modelos del visor (~30 MB) no cambian durante la demo: que el navegador los guarde un día.
  async headers() {
    return [{ source: "/modelos/:archivo*", headers: [{ key: "Cache-Control", value: "public, max-age=86400" }] }];
  },
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
