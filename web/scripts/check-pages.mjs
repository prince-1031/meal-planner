import { resolve } from "node:path";
import { build } from "vite";

// Render production components against in-memory data, without loading local API settings.
process.env.NODE_ENV = "production";
await build({
  configFile: false,
  envFile: false,
  publicDir: false,
  resolve: { alias: { "@": resolve("src") } },
  esbuild: { jsx: "automatic" },
  build: {
    ssr: "scripts/render-check.tsx",
    outDir: ".build-tmp/pages",
    emptyOutDir: false,
    rollupOptions: { output: { entryFileNames: "check.mjs" } },
  },
});
await import("../.build-tmp/pages/check.mjs");
