import { resolve } from 'node:path';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

// Two pages: the touch panel (index.html) and the settings window (settings.html).
export default defineConfig({
  plugins: [svelte()],
  clearScreen: false,
  server: { port: 5173, strictPort: true, fs: { allow: ['..'] } },
  build: {
    // The panel on the PC (WebView2), and tablets: an iPad of 2017 stops at iPadOS 16.
    target: ['chrome110', 'safari16.4'],
    rollupOptions: {
      input: {
        panel: resolve(import.meta.dirname, 'index.html'),
        settings: resolve(import.meta.dirname, 'settings.html'),
      },
    },
  },
  test: { include: ['src/**/*.test.ts'] },
});
