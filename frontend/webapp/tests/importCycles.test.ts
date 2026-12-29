// No module may need itself through others: what works would depend on which one is loaded first.
import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const SOURCES = fileURLToPath(new URL('../src', import.meta.url));
// An import of types alone is gone before the page runs.
const IMPORTED = /^(?:import|export)\s+(?!type\s)[^;]*?from\s+'(\.[^']+)'/gm;

/** The modules of the page that this file loads. */
function importsOf(file: string): string[] {
  const paths = [...readFileSync(file, 'utf8').matchAll(IMPORTED)].map(([, path]) => resolve(dirname(file), path.replace(/\?raw$/, '')));
  return paths.map((path) => (existsSync(`${path}.ts`) ? `${path}.ts` : path)).filter((path) => path.startsWith(SOURCES));
}

/** The first way that leads from a module back to it; empty when there is none. */
function findCycle(files: string[]): string[] {
  const done = new Set<string>();
  /** Follow the imports of the last file on this way. */
  const follow = (way: string[]): string[] => {
    const file = way[way.length - 1];
    if (way.indexOf(file) < way.length - 1) return way.slice(way.indexOf(file));
    if (done.has(file)) return [];
    for (const next of importsOf(file)) {
      const cycle = follow([...way, next]);
      if (cycle.length > 0) return cycle;
    }
    done.add(file);
    return [];
  };
  return files.map((file) => follow([file])).find((cycle) => cycle.length > 0) ?? [];
}

test('the modules of the page load in one direction', () => {
  const files = readdirSync(SOURCES, { recursive: true, encoding: 'utf8' }).filter((name) => /\.(ts|vue)$/.test(name));
  assert.ok(files.length > 100);
  assert.deepEqual(findCycle(files.map((name) => resolve(SOURCES, name))), []);
});
