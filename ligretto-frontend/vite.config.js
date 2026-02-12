import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { fileURLToPath, URL } from "node:url";

export default defineConfig({
  plugins: [vue()],
    server: {
    host: '0.0.0.0', // Erlaubt Zugriff von außen
    port: 5173      // Stellen Sie sicher, dass dieser Port in docker-compose.yml gemappt ist
  },
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
});
