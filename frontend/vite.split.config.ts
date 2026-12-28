// Route-split production build for a real web server (needs SPA fallback to index.html).
// Usage: npx vite build --config vite.split.config.ts
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "/",
  publicDir: false,
  server: {host:"127.0.0.1",proxy:{"/api":{target:"http://127.0.0.1:8000"}}},
  preview: {host:"127.0.0.1",proxy:{"/api":{target:"http://127.0.0.1:8000"}}},
  define: {
    "import.meta.env.VITE_ROUTER_MODE": JSON.stringify("history"),
    "import.meta.env.VITE_HARNESS_URL": JSON.stringify(""),
  },
  build: { outDir: "dist", assetsInlineLimit: 0, manifest: true },
});
