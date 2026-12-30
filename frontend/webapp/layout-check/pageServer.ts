// Serves the built page with the sample answers of the tests, so that no app and no sound device is needed.
import { existsSync, readFileSync } from 'node:fs';
import { createServer, type Server, type ServerResponse } from 'node:http';
import type { AddressInfo } from 'node:net';
import { extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { LONG_AUDITION, LONG_READINGS, LONG_FILTER_TIME_US, type ShownState } from './shownStates.ts';

export const BUILT_PAGE = fileURLToPath(new URL('../dist', import.meta.url));
const SAMPLES_FILE = new URL('../tests/apiSamples.json', import.meta.url);
const TYPES: Record<string, string> = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2' };
const TELEMETRY_PATH = '/api/telemetry/stream';
export const TELEMETRY_EVERY_MS = 250;

export interface WindowSize { width: number; height: number }
/**
 * What is served now; it is read at every request. `setup` answers the question of the first start, empty while it is
 * open; `hasWeakMic` makes every microphone sound like a telephone.
 */
export interface Served { size: WindowSize; shown: ShownState; setup: string; hasWeakMic: boolean }

interface SavedSettings { global: Record<string, unknown>; graph: Record<string, unknown>; layout: Record<string, unknown>; nodes: Record<string, { params: Record<string, unknown> }>; ui: Record<string, unknown> }
type Sample = { data: Record<string, unknown> & { settings?: SavedSettings; graph?: Record<string, unknown> } };

const samples = JSON.parse(readFileSync(SAMPLES_FILE, 'utf8')) as Record<string, Sample>;
/** Every node, so that every dialog can be opened. */
export const NODES = Object.keys(samples['GET /api/state'].data.settings?.nodes ?? {});
const EVERY_NODE = {
  active_nodes: NODES,
  edges: NODES.slice(1).map((node, i) => ({ source_id: NODES[i], target_id: node, target_port: 'main' })),
  audition: { mode: 'multi', selected_node_ids: [] },
};

/** A Bluetooth headset during a call, with a long name. */
const WEAK_MIC = { name: 'Headset Microphone (WH-1000XM5 Hands-Free AG Audio)', rates: [16000] };

/** The answer to a request, from the samples; the saved window has the size that is checked. */
function answerTo(key: string, { size, shown, setup, hasWeakMic }: Served): object {
  const known = Object.keys(samples).find((name) => name.replace(/[{}]/g, '') === key);
  const data = structuredClone(known ? samples[known].data : {});
  if (key === 'GET /api/profiles') data.current = setup;
  if (key === 'GET /api/devices' && hasWeakMic) for (const mic of data.inputs as object[]) Object.assign(mic, WEAK_MIC);
  if (data.settings?.global && hasWeakMic) data.settings.global.input_device_name = WEAK_MIC.name;
  if (key === 'GET /api/state') Object.assign(data, shown.isCrowded ? LONG_READINGS : {}, shown.state);
  if (key === 'GET /api/output-routing') Object.assign(data, shown.routing);
  if (shown.isCrowded && key === 'POST /api/audition') Object.assign(data, LONG_AUDITION);
  if (shown.isCrowded && data.settings?.nodes) data.settings.nodes.speech_gate.params.gateMode = 'observe';
  if (data.settings?.ui) {
    Object.assign(data.settings, { graph: EVERY_NODE, layout: { node_positions: {} } });
    data.settings.ui = { window_width: size.width, window_height: size.height };
  }
  return { success: true, code: 'OK', message: '', data };
}

/** Stream the sample readings to the page until it closes the connection. */
function sendTelemetry(answer: ServerResponse, served: Served): void {
  answer.writeHead(200, { 'content-type': 'text/event-stream' });
  let count = 0;
  /** Write one reading as an event; none while the readings are paused. */
  const send = (): void => {
    if (served.shown.mode !== 'answers') return;
    const data = { ...samples['GET /api/telemetry/snapshot'].data, timestamp_ns: ++count };
    if (served.shown.isCrowded) Object.assign(data, { total_dsp_us: LONG_FILTER_TIME_US });
    answer.write(`id: ${count}\nevent: telemetry\ndata: ${JSON.stringify({ v: 1, seq: count, t_ns: count, data })}\n\n`);
  };
  send();
  const timer = setInterval(send, TELEMETRY_EVERY_MS);
  answer.on('close', () => clearInterval(timer));
}

/** The server and its address. */
export async function servePage(served: Served): Promise<{ server: Server; address: string }> {
  const server = createServer((request, answer) => {
    const { pathname } = new URL(request.url ?? '/', 'http://localhost');
    if (pathname === TELEMETRY_PATH) return void sendTelemetry(answer, served);
    if (pathname.startsWith('/api/')) {
      if (served.shown.mode === 'waits') return;
      answer.writeHead(served.shown.mode === 'refuses' ? 503 : 200, { 'content-type': 'application/json' });
      return void answer.end(JSON.stringify(answerTo(`${request.method} ${pathname}`, served)));
    }
    const file = join(BUILT_PAGE, pathname === '/' ? 'index.html' : pathname);
    if (!existsSync(file)) return void answer.writeHead(404).end();
    answer.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream' }).end(readFileSync(file));
  });
  await new Promise<void>((done) => server.listen(0, '127.0.0.1', done));
  return { server, address: `http://127.0.0.1:${(server.address() as AddressInfo).port}/` };
}
