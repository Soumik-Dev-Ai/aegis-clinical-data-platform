// Builds the clearly identified interface test harness into public/harness/.
// Usage: npx vite build --config vite.harness.config.ts
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

export default defineConfig({
  plugins: [react(), tailwindcss(), viteSingleFile()],
  publicDir: false,
  define: { "import.meta.env.VITE_HARNESS_URL": JSON.stringify("") },
  build: { outDir: "public/harness", emptyOutDir: true, rollupOptions: { input: "harness.html" } },
});
