import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  define: { "import.meta.env.VITE_HARNESS_URL": JSON.stringify("") },
  test: { environment: "jsdom", setupFiles: "./tests/setup.ts", include: ["tests/**/*.test.{ts,tsx}"], testTimeout: 20000 },
});
