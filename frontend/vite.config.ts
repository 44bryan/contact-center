import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The dev server proxies API, webhook and WebSocket traffic to the backend so the browser stays same-origin.
const target = process.env.VITE_API_PROXY || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target, changeOrigin: true },
      "/ws": { target, ws: true, changeOrigin: true },
    },
  },
});
