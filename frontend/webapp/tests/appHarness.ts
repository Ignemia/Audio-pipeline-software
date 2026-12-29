// The app's state modules under node: missing file endings, the two audio players, a window and a server.
// Import the modules under test with `await import` after this file.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { afterEach, beforeEach } from 'node:test';
import 'vue'; // loaded before the fake window and document, so Vue does not take them for a browser
import { resetPlayers } from './fakePlayers.ts';

const FAKE_PLAYERS = new URL('./fakePlayers.ts', import.meta.url).href;
const PLAYERS = ['../audio/AecEchoTestBurstPlayer', '../audio/BrowserAudioMonitorPlayer'];

registerHooks({
  /** Adds the missing .ts and replaces the players, which need a real sound device. */
  resolve(specifier, context, next) {
    const ours = context.parentURL?.includes('/webapp/src/') ?? false;
    if (ours && PLAYERS.includes(specifier)) return next(FAKE_PLAYERS, context);
    const bare = ours && specifier.startsWith('.') && !/\.\w+(\?raw)?$/.test(specifier);
    return next(bare ? `${specifier}.ts` : specifier, context);
  },
  /** A file asked for with ?raw is its text, as Vite gives it. */
  load(url, context, next) {
    if (!url.endsWith('?raw')) return next(url, context);
    const text = readFileSync(new URL(url.slice(0, -'?raw'.length)), 'utf8');
    return { format: 'module', source: `export default ${JSON.stringify(text)};`, shortCircuit: true };
  },
});

export interface SentRequest {
  method: string;
  path: string;
  body: Record<string, unknown> | null;
}

export interface Answer {
  data?: Record<string, unknown>;
  isRefused?: boolean;
  /** The server's reason for a refusal. */
  message?: string;
  /** Nothing answers, as when the app is gone. */
  isLost?: boolean;
}

/** One request the page may send: `needs` are the fields it must carry, `body` the ones it may, null for any. */
interface ApiSample {
  data: Record<string, unknown>;
  needs?: string[];
  body?: Record<string, unknown> | null;
}

/**
 * Real requests and answers by "METHOD /path"; {gate} in a path stands for any one name.
 * tests/test_api/test_webapp_samples.py sends the same ones to the real server.
 */
export const samples: Record<string, ApiSample> = JSON.parse(
  readFileSync(new URL('./apiSamples.json', import.meta.url), 'utf8'),
);
const patterns = Object.keys(samples).map((key) => ({ key, regex: new RegExp(`^${key.replace(/\{[^}]+\}/g, '[^/]+')}$`) }));

export const REFUSAL = 'Refused by the test.';

/** What the page sent, in order. */
export const requests: SentRequest[] = [];
/**
 * Answers by "METHOD /path". Without one a change gets the sample answer and a read an empty one,
 * so that no test depends on values it did not ask for.
 */
export const answers: Record<string, Answer> = {};
/** Requests the server would not understand; one of them fails the test. */
const mistakes: string[] = [];
const holds: Array<{ key: string; answered: Promise<Answer | undefined> }> = [];

/** The requests that would change something on the server. */
export function writes(): SentRequest[] {
  return requests.filter((request) => request.method !== 'GET');
}

/** The bodies sent to one address, in order. */
export function sentTo(key: string): Array<Record<string, unknown>> {
  return requests.filter(({ method, path }) => `${method} ${path}` === key).map(({ body }) => body ?? {});
}

/** Let the requests that nothing waits for finish. */
export async function settle(): Promise<boolean> {
  for (let turn = 0; turn < 5; turn++) await new Promise((done) => setImmediate(done));
  return true;
}

/**
 * Keeps the page's timers until the test runs them, so that no test waits for real time.
 * The returned function runs those that nobody cancelled meanwhile, and lets the answers arrive.
 */
export function holdPageTimers(): () => Promise<boolean> {
  const waiting = new Map<number, () => void>();
  let lastId = 0;
  window.setTimeout = ((run: () => void) => {
    waiting.set(++lastId, run);
    return lastId;
  }) as unknown as typeof window.setTimeout;
  window.clearTimeout = ((id: number) => void waiting.delete(id)) as unknown as typeof window.clearTimeout;
  return async () => {
    await settle();
    for (const [id, run] of [...waiting]) if (waiting.delete(id)) run();
    return settle();
  };
}

/** Keeps the next request to an address waiting; call the result to let it be answered. */
export function holdNext(key: string): (answer?: Answer) => void {
  let release: (answer?: Answer) => void = () => {};
  holds.push({ key, answered: new Promise((done) => (release = done)) });
  return (answer) => release(answer);
}

/** What the page has sent so far that the server would not understand; the caller takes it over. */
export function takeMistakes(): string[] {
  return mistakes.splice(0);
}

/** Notes a request with a wrong address, an unknown field or without a field that it needs. */
function checkRequest(key: string, body: Record<string, unknown> | null): ApiSample | undefined {
  const sample = samples[key] ?? samples[patterns.find(({ regex }) => regex.test(key))?.key ?? ''];
  if (!sample) {
    mistakes.push(`${key} is no address in apiSamples.json`);
    return undefined;
  }
  for (const field of sample.needs ?? []) if (body?.[field] === undefined) mistakes.push(`${key} without ${field}`);
  if (sample.body) {
    for (const field of Object.keys(body ?? {})) if (!(field in sample.body)) mistakes.push(`${key} with unknown ${field}`);
  }
  return sample;
}

/** The sample answer to a change; a block size and a chosen selection come back as they were sent. */
function sampleAnswer(key: string, sample: ApiSample | undefined, body: Record<string, unknown> | null): Record<string, unknown> {
  if (key.startsWith('GET ') || !sample) return {};
  const data = structuredClone(sample.data);
  if (key === 'PUT /api/global' && body?.buffer) data.engine_config = { buffer_size: Number(body.buffer) };
  if (key === 'POST /api/audition') {
    const ids = (body?.selected_node_ids ?? []) as string[];
    const single = ['input', 'output'].includes(ids[0]) ? ids[0] : 'solo';
    Object.assign(data, { mode: body?.mode ?? single, selected_node_ids: ids });
  }
  return data;
}

/** Records the request and gives the answer prepared for it. */
async function fakeServer(path: string, init: { method: string; body?: string }) {
  const key = `${init.method} ${path}`;
  const body = init.body ? JSON.parse(init.body) : null;
  requests.push({ method: init.method, path, body });
  const sample = checkRequest(key, body);
  let answer = answers[key] ?? {};
  const held = holds.findIndex((hold) => hold.key === key);
  if (held >= 0) answer = (await holds.splice(held, 1)[0].answered) ?? answer;
  if (answer.isLost) throw new TypeError('Failed to fetch');
  const isAccepted = !answer.isRefused;
  return {
    ok: isAccepted,
    status: isAccepted ? 200 : 400,
    json: async () => (isAccepted
      ? { success: true, message: '', data: answer.data ?? sampleAnswer(key, sample, body) }
      : { success: false, message: answer.message ?? REFUSAL, data: answer.data ?? null }),
  };
}

/** For the start of a test: nothing sent, no prepared answer, and the fake server answers again. */
export function resetPage(): void {
  requests.length = 0;
  mistakes.length = 0;
  holds.length = 0;
  for (const key of Object.keys(answers)) delete answers[key];
  resetPlayers();
  globalThis.fetch = fakeServer as unknown as typeof fetch;
}

afterEach(() => {
  assert.deepEqual(takeMistakes(), [], 'the page sent requests the server does not know');
});

/** A toast's timer must not keep the test process alive. */
function later(run: () => void, delayMs: number): NodeJS.Timeout {
  return setTimeout(run, delayMs).unref();
}

Object.assign(globalThis, {
  window: { location: { hash: '' }, setTimeout: later, clearTimeout, setInterval: () => 0, clearInterval: () => {} },
  document: { getElementById: () => null, querySelector: () => null, querySelectorAll: () => [] },
  fetch: fakeServer,
});

// The state of the page, loaded now that there is a window, so that every test can start from the same one.
const { connection } = await import('../src/workstation/connection.ts');
const { activeNodes, globalState, graphEdges, nodePositions, nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');
const defaults = await import('../src/constants/pipelineDefaults.ts');
const AT_LOAD = JSON.stringify({ connection, popup, ui });

/**
 * Every test starts from the page as it was loaded, whatever ran before it: no connection, no toast, no
 * dialog, the built-in settings, cards and wires, and timers that run. A file's own beforeEach runs after this one.
 */
beforeEach(() => {
  Object.assign(window, { setTimeout: later, clearTimeout });
  const start = JSON.parse(AT_LOAD);
  Object.assign(connection, start.connection);
  Object.assign(popup, start.popup);
  Object.assign(ui.toast, start.ui.toast);
  Object.assign(ui, { ...start.ui, toast: ui.toast });
  Object.assign(nodeStates, defaults.createDefaultNodeStates());
  Object.assign(globalState, defaults.createDefaultGlobalState());
  Object.assign(nodePositions, defaults.createDefaultNodePositions());
  graphEdges.value = defaults.createDefaultGraphEdges();
  activeNodes.clear();
  for (const id of defaults.DEFAULT_CHAIN) activeNodes.add(id);
});
