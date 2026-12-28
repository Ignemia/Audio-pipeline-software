import { cpSync, createReadStream, existsSync, mkdirSync, statSync } from 'fs';
import type { IncomingMessage, ServerResponse } from 'http';
import { resolve, sep } from 'path';
import { defineConfig, type Plugin } from 'vite';
import vue from '@vitejs/plugin-vue';
import { DECK_TITLE } from './src/deckTitle';

const DECK_DATA_DIR = resolve(__dirname, '../../docs/deck_data');
const DECK_DATA_PREFIX = '/deck_data/';
const DECK_OUT_DIR = resolve(__dirname, '../../docs/plans');

function copyDeckDataPlugin(): Plugin {
  return {
    name: 'copy-deck-data',
    closeBundle() {
      const dst = resolve(DECK_OUT_DIR, 'deck_data');
      if (existsSync(DECK_DATA_DIR)) {
        mkdirSync(dst, { recursive: true });
        cpSync(DECK_DATA_DIR, dst, { recursive: true });
      }
    },
  };
}

function deckTitlePlugin(): Plugin {
  return {
    name: 'deck-title',
    transformIndexHtml: (html) => html.replace('%DECK_TITLE%', DECK_TITLE),
  };
}

function serveDeckData(req: IncomingMessage, res: ServerResponse): void {
  const urlPath = decodeURIComponent((req.url ?? '').split('?')[0] ?? '');
  const filePath = resolve(DECK_DATA_DIR, '.' + sep + urlPath);
  const isInside = filePath.startsWith(DECK_DATA_DIR + sep);
  if (!isInside || !existsSync(filePath) || !statSync(filePath).isFile()) {
    res.statusCode = 404;
    res.end(`deck_data file not found: ${urlPath}`);
    return;
  }
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  createReadStream(filePath).pipe(res);
}

/** Serves docs/deck_data at ./deck_data/ in `vite dev` / `vite preview` (otherwise the SPA fallback returns index.html). */
function serveDeckDataPlugin(): Plugin {
  return {
    name: 'serve-deck-data',
    configureServer(server) {
      server.middlewares.use(DECK_DATA_PREFIX, serveDeckData);
    },
    configurePreviewServer(server) {
      server.middlewares.use(DECK_DATA_PREFIX, serveDeckData);
    },
  };
}

export default defineConfig({
  plugins: [vue(), copyDeckDataPlugin(), serveDeckDataPlugin(), deckTitlePlugin()],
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
    outDir: DECK_OUT_DIR,
    emptyOutDir: false,
    rollupOptions: {
      output: {
        manualChunks(id: string): string | undefined {
          if (id.includes('node_modules/three') || id.includes('node_modules\\three')) {
            return 'three';
          }
          if (id.includes('node_modules/vue') || id.includes('node_modules\\vue')) {
            return 'vue';
          }
          if (id.includes('node_modules/axios') || id.includes('node_modules\\axios')) {
            return 'axios';
          }
          return undefined;
        },
      },
    },
  },
});
