import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// During development, requests to /api go to the FastAPI server on port 8000.
export default defineConfig({
  // On GitHub Pages the site lives at /<repo-name>/; the workflow sets VITE_BASE_PATH.
  base: process.env.VITE_BASE_PATH || "/",
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
