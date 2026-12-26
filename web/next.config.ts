import type { NextConfig } from "next";

// MQ_SITE=1 builds the public site alone, as plain files with no server: only
// layout.site.tsx and page.site.tsx are picked up. Without it, everything is built,
// including the dashboard that needs the API. Both use .next while building, so building
// the site replaces a built dashboard: run `pnpm build` again before `pnpm start`.
const site = process.env.MQ_SITE === "1";

const nextConfig: NextConfig = {
  pageExtensions: site ? ["site.tsx"] : ["site.tsx", "tsx", "ts"],
  ...(site
    ? {
        output: "export" as const,
        basePath: process.env.MQ_SITE_BASE ?? "",
        distDir: ".next-site",
      }
    : { cacheComponents: true, partialPrefetching: true }),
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
