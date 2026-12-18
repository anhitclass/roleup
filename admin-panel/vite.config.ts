import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// Panel production me https://<domain>/panel/ par khulta hai (nginx dist/ folder serve karta hai).
// Local development: `npm run dev` -> http://localhost:5173/panel/ ; /api ki requests Django (port 8001) ko jaati hain.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    base: "/panel/",
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        "/api": { target: env.VITE_PROXY_TARGET || "http://localhost:8001", changeOrigin: true },
      },
    },
    build: { outDir: "dist", sourcemap: false },
  };
});
