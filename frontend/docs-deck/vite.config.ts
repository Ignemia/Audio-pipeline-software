import { cpSync, existsSync, mkdirSync } from 'fs';
import { resolve } from 'path';
import { defineConfig, type Plugin } from 'vite';
import vue from '@vitejs/plugin-vue';

function copyDeckDataPlugin(): Plugin {
  return {
    name: 'copy-deck-data',
    closeBundle() {
      const src = resolve(__dirname, '../../docs/deck_data');
      const dst = resolve(__dirname, '../../docs/plans/deck_data');
      if (existsSync(src)) {
        mkdirSync(dst, { recursive: true });
        cpSync(src, dst, { recursive: true });
      }
    },
  };
}

export default defineConfig({
  plugins: [vue(), copyDeckDataPlugin()],
  base: './',
  resolve: {
    alias: {
      '@shared': resolve(__dirname, '../shared/src'),
      '@': resolve(__dirname, './src'),
    },
  },
  css: {
    preprocessorOptions: {
      stylus: {
        imports: [resolve(__dirname, '../shared/src/styles/tokens.styl')],
      },
    },
  },
  build: {
    outDir: resolve(__dirname, '../../docs/plans'),
    emptyOutDir: false,
  },
});
