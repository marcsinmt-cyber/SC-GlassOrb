import { resolve } from 'node:path';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

// Two pages: the touch panel (index.html) and the settings window (settings.html).
export default defineConfig({
  plugins: [svelte()],
  clearScreen: false,
  server: { port: 5173, strictPort: true, fs: { allow: ['..', '../..'] } },
  build: {
    target: 'chrome110',
    rollupOptions: {
      input: {
        panel: resolve(import.meta.dirname, 'index.html'),
        settings: resolve(import.meta.dirname, 'settings.html'),
      },
    },
  },
  test: { include: ['src/**/*.test.ts'] },
});
