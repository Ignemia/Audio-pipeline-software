import { resolve } from 'path';
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

// The running app (run.ps1 / run.sh); "npm run dev" forwards the page's API requests to it.
const APP_ADDRESS = 'http://127.0.0.1:8765';

export default defineConfig({
  // Keep inter-element whitespace like the legacy static HTML (inline pills/badges rely on it).
  plugins: [vue({ template: { compilerOptions: { whitespace: 'preserve' } } })],
  base: '/',
  server: {
    proxy: { '/api': APP_ADDRESS },
  },
  resolve: {
    alias: {
      '@shared': resolve(__dirname, '../shared/src'),
      '@': resolve(__dirname, './src'),
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'index.html'),
        review: resolve(__dirname, 'review.html'),
      },
    },
  },
});
