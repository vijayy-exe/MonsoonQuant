import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    ".next-site/**",
    "build/**",
    "next-env.d.ts",
    // Vendored, pre-minified third-party bundle (copied from
    // maplibre-gl/dist so it can be served as a static worker script,
    // not source we own).
    "public/maplibre-gl-worker.mjs",
  ]),
]);

export default eslintConfig;
