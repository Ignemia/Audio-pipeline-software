// The app's state modules under node: missing file endings, the two audio players, a window and a server.
// Import the modules under test with `await import` after this file.
import { registerHooks } from 'node:module';
import 'vue'; // loaded before the fake window and document, so Vue does not take them for a browser

const stub = (code: string): { url: string; shortCircuit: true } => ({ url: `data:text/javascript,${code}`, shortCircuit: true });
const SILENT_PLAYERS: Record<string, string> = {
  '../audio/AecEchoTestBurstPlayer': 'export class AecEchoTestBurstPlayer { isPlaying() { return false; } }',
  '../audio/BrowserAudioMonitorPlayer':
    'export class BrowserAudioMonitorPlayer { isPlaying() { return false; } setEngineBufferSize() {} async stop() {} }',
};

registerHooks({
  /** Adds the missing .ts and leaves the players out, which need a real sound device. */
  resolve(specifier, context, next) {
    const ours = context.parentURL?.includes('/webapp/src/') ?? false;
    if (ours && specifier in SILENT_PLAYERS) return stub(SILENT_PLAYERS[specifier]);
    const bare = ours && specifier.startsWith('.') && !/\.\w+$/.test(specifier);
    return next(bare ? `${specifier}.ts` : specifier, context);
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
}

/** What the page sent, in order. */
export const requests: SentRequest[] = [];
/** Answers by "METHOD /path"; every other request succeeds without data. */
export const answers: Record<string, Answer> = {};

/** The requests that would change something on the server. */
export function writes(): SentRequest[] {
  return requests.filter((request) => request.method !== 'GET');
}

/** Let the requests that nothing waits for finish. */
export async function settle(): Promise<boolean> {
  for (let turn = 0; turn < 5; turn++) await new Promise((done) => setImmediate(done));
  return true;
}

/** Records the request and gives the answer prepared for it. */
async function fakeServer(path: string, init: { method: string; body?: string }) {
  requests.push({ method: init.method, path, body: init.body ? JSON.parse(init.body) : null });
  const answer = answers[`${init.method} ${path}`] ?? {};
  const isAccepted = !answer.isRefused;
  return {
    ok: isAccepted,
    status: isAccepted ? 200 : 400,
    json: async () => ({ success: isAccepted, data: answer.data ?? {} }),
  };
}

/** For the start of a test: nothing sent, no prepared answer, and the fake server answers again. */
export function resetPage(): void {
  requests.length = 0;
  for (const key of Object.keys(answers)) delete answers[key];
  globalThis.fetch = fakeServer as unknown as typeof fetch;
}

/** A toast's timer must not keep the test process alive. */
function later(run: () => void, delayMs: number): NodeJS.Timeout {
  return setTimeout(run, delayMs).unref();
}

Object.assign(globalThis, {
  window: { location: { hash: '' }, setTimeout: later, clearTimeout, setInterval: () => 0, clearInterval: () => {} },
  document: { getElementById: () => null, querySelector: () => null, querySelectorAll: () => [] },
  fetch: fakeServer,
});
