import { Agent } from "node:http";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The small development server of Django can lose a request if too many connections open at once.
// So we keep a few connections open and use them again.
const fewConnections = new Agent({ keepAlive: true, maxSockets: 4 });

export default defineConfig(({ command }) => ({
  plugins: [react(), tailwindcss()],
  // On the live server Django serves the built files from /static/.
  base: command === "build" ? "/static/" : "/",
  server: {
    // While we develop, Vite sends every /api/ request to Django.
    // The browser sees only one address, so we do not need open CORS rules.
    proxy: { "/api": { target: "http://127.0.0.1:8000", agent: fewConnections } },
  },
}));
