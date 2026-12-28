import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

// The browser only ever talks to this server; /api is forwarded to the backend.
// Same origin means the login cookie works without any CORS setup.
const apiPort = process.env.API_PORT ?? '8000';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: { '/api': `http://localhost:${apiPort}` } },
  test: { environment: 'jsdom', include: ['src/**/*.test.{ts,tsx}'] },
});
