import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig(({ command }) => ({
  plugins: [react(), tailwindcss()],
  // On the live server Django serves the built files from /static/.
  base: command === "build" ? "/static/" : "/",
  server: {
    // While we develop, Vite sends every /api/ request to Django.
    // The browser sees only one address, so we do not need open CORS rules.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
}));
