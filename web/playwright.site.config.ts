import { defineConfig } from "@playwright/test";

/** Tests of the public page, served as the plain files that get published. */
export default defineConfig({
  testDir: "./tests/site",
  use: {
    baseURL: "http://127.0.0.1:3223",
    // On a Mac, `MQ_BROWSER=chrome` uses the Chrome that is already installed.
    channel: process.env.MQ_BROWSER,
  },
  webServer: {
    command: "python3 -m http.server 3223 --bind 127.0.0.1 --directory .next-site",
    url: "http://127.0.0.1:3223",
  },
});
