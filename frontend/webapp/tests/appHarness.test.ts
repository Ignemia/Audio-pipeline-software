// The stand-ins of the other tests are no kinder than the real thing.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { beforeEach, test } from 'node:test';
import { REFUSAL, answers, holdNext, holdPageTimers, resetPage, samples, sentTo, takeMistakes } from './appHarness.ts';
import * as fake from './fakePlayers.ts';

const { AecEchoTestBurstPlayer } = await import('../src/audio/AecEchoTestBurstPlayer.ts');
const { BrowserAudioMonitorPlayer } = await import('../src/audio/BrowserAudioMonitorPlayer.ts');
const { apiCall, dataOf, messageOf } = await import('../src/workstation/wsHttp.ts');
const { player } = await import('../src/workstation/wsTransport.ts');
const { connection } = await import('../src/workstation/connection.ts');
const state = await import('../src/workstation/wsState.ts');

/** Everything of the page state that a test can change, as plain values. */
const pageNow = (): unknown => JSON.parse(JSON.stringify({
  connection, ui: state.ui, popup: state.popup, nodes: state.nodeStates, global: state.globalState,
  places: state.nodePositions, wires: state.graphEdges.value, cards: [...state.activeNodes],
}));
const loaded = pageNow();
const timersNow = (): unknown[] => [window.setTimeout, window.clearTimeout];
const loadedTimers = timersNow();

const ONLY_IN_TESTS = ['constructor', 'endStream'];
const methodsOf = (type: { prototype: object }): string[] => Object.getOwnPropertyNames(type.prototype);

beforeEach(resetPage);

test('the page plays through the fake players', () => {
  assert.ok(player instanceof fake.BrowserAudioMonitorPlayer);
});

test('the fake players have every method the page calls, and none the real ones lack', () => {
  const folder = new URL('../src/workstation/', import.meta.url);
  const source = readdirSync(folder).map((name) => readFileSync(new URL(name, folder), 'utf8')).join('\n');
  const pairs = [
    ['player', fake.BrowserAudioMonitorPlayer, BrowserAudioMonitorPlayer],
    ['burstPlayer', fake.AecEchoTestBurstPlayer, AecEchoTestBurstPlayer],
  ] as const;
  for (const [name, stand, real] of pairs) {
    const called = [...source.matchAll(new RegExp(`\\b${name}\\.(\\w+)\\(`, 'g'))].map((found) => found[1]);
    assert.ok(called.length > 0, name);
    for (const method of called) assert.ok(methodsOf(stand).includes(method), `${name}.${method}`);
    for (const method of methodsOf(stand)) {
      if (!ONLY_IN_TESTS.includes(method)) assert.ok(methodsOf(real).includes(method), `${name}.${method}`);
    }
  }
});

test('a change without a prepared answer gets the sample answer', async () => {
  const answer = dataOf(await apiCall('POST', '/api/monitor', { enabled: true }));
  assert.deepEqual(answer, samples['POST /api/monitor'].data);
  assert.deepEqual(dataOf(await apiCall('PUT', '/api/nodes/hpf', {})), samples['PUT /api/nodes/{gate}'].data);
});

test('a refusal carries a reason, and a lost request throws like fetch', async () => {
  answers['PUT /api/global'] = { isRefused: true };
  const refused = await apiCall('PUT', '/api/global', {});
  assert.deepEqual([refused.ok, refused.status, messageOf(refused, '')], [false, 400, REFUSAL]);
  answers['PUT /api/global'] = { isLost: true };
  await assert.rejects(apiCall('PUT', '/api/global', {}), TypeError);
});

test('a held request waits for its answer while the next one goes through', async () => {
  const release = holdNext('PUT /api/nodes/gate');
  const order: string[] = [];
  const first = apiCall('PUT', '/api/nodes/gate', { mode: 'adv' }).then((result) => order.push(messageOf(result, 'taken')));
  await apiCall('PUT', '/api/nodes/gate', { mode: 'basic' }).then(() => order.push('second'));
  release({ isRefused: true, message: 'first' });
  await first;
  assert.deepEqual(order, ['second', 'first']);
  assert.deepEqual(sentTo('PUT /api/nodes/gate').map((body) => body.mode), ['adv', 'basic']);
});

test('a wrong address, an unknown field and a missing field are mistakes', async () => {
  await apiCall('PUT', '/api/setting', {});
  await apiCall('GET', '/api/devises');
  await apiCall('POST', '/api/global', {});
  await apiCall('PUT', '/api/global', { microphone: 'Line' });
  await apiCall('POST', '/api/monitor', {});
  await apiCall('PUT', '/api/global', { mic: 'Line' });
  assert.deepEqual(takeMistakes(), [
    'PUT /api/setting is no address in apiSamples.json',
    'GET /api/devises is no address in apiSamples.json',
    'POST /api/global is no address in apiSamples.json',
    'PUT /api/global with unknown microphone',
    'POST /api/monitor without enabled',
  ]);
});

// These two run in this order: the first leaves everything changed, the second must not see any of it.
test('a test changes the page', () => {
  Object.assign(connection, { online: true, isOffline: false, isHydrating: true });
  Object.assign(state.ui.toast, { visible: true, message: 'left behind', variant: 'error' });
  Object.assign(state.ui, { help: { key: 'gate' }, importReportOpen: true, selectedNodeId: 'gate' });
  Object.assign(state.popup, { nodeType: 'gate', tempState: { bypassed: true }, snapshot: { bypassed: false } });
  state.nodeStates.gate.thresh = -3;
  state.globalState.mic = 'Left behind';
  state.nodePositions.gate = { x: 1, y: 2 };
  state.graphEdges.value = [];
  state.activeNodes.clear();
  holdPageTimers();
});

test('every test starts from the page as it was loaded', () => {
  assert.deepEqual(pageNow(), loaded);
  assert.ok(timersNow().every((timer, index) => timer === loadedTimers[index]), 'the timers run again');
});
