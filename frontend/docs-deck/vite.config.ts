import { createReadStream, existsSync, statSync } from 'fs';
import type { IncomingMessage, ServerResponse } from 'http';
import { resolve, sep } from 'path';
import { defineConfig, type Plugin } from 'vite';
import vue from '@vitejs/plugin-vue';
import { DECK_TITLE } from './src/deckTitle';

const DECK_DATA_DIR = resolve(__dirname, '../../docs/deck_data');
const DECK_DATA_PREFIX = '/deck_data/';
const DECK_OUT_DIR = resolve(__dirname, '../../docs/plans');

/** Writes the deck's name into index.html. */
function deckTitlePlugin(): Plugin {
  return {
    name: 'deck-title',
    /** Replaces the placeholder of the title. */
    transformIndexHtml: (html) => html.replace('%DECK_TITLE%', DECK_TITLE),
  };
}

/** Answers a request of the dev server with a file of docs/deck_data. */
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

/** Serves docs/deck_data at ./deck_data/ in `vite dev` (otherwise the SPA fallback returns index.html). */
function serveDeckDataPlugin(): Plugin {
  return {
    name: 'serve-deck-data',
    /** Adds the deck data address to the dev server. */
    configureServer(server) {
      server.middlewares.use(DECK_DATA_PREFIX, serveDeckData);
    },
  };
}

export default defineConfig({
  plugins: [vue(), serveDeckDataPlugin(), deckTitlePlugin()],
  base: './',
  resolve: {
    alias: {
      '@shared': resolve(__dirname, '../shared/src'),
      '@': resolve(__dirname, './src'),
    },
  },
  css: {
    preprocessorOptions: {
      // the key is the file ending, not the name of the language
      styl: {
        // without the mixins Stylus drops a call such as ra-flex-row() and says nothing
        imports: ['tokens.styl', 'mixins.styl'].map((name) => resolve(__dirname, '../shared/src/styles', name)),
      },
    },
  },
  build: {
    outDir: DECK_OUT_DIR,
    emptyOutDir: false,
    rollupOptions: {
      output: {
        /** Keeps the libraries in files of their own. */
        manualChunks(id: string): string | undefined {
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
