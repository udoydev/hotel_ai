import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// strictPort: true -> if port 5173 is busy, Vite stops with an error instead of silently
// moving to 5174. The backend only allows CORS from port 5173 (backend/config/settings.py),
// so a silent port change would make every API call fail with "Cannot reach the server".
export default defineConfig({ plugins: [react()], server: { port: 5173, strictPort: true } });
