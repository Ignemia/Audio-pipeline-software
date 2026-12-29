// The delay of each filter: the line in its dialog and the list behind "Total delay".
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { resetPage } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { delayPartsText, longestFirst, nodeDelayText, readNodeDelays, shortMs } = await import('../src/workstation/nodeDelays.ts');
const { setOffline } = await import('../src/workstation/connection.ts');
const { totalDelayText } = await import('../src/workstation/statusBarTexts.ts');
const { NO_VALUE } = await import('../src/workstation/statsView.ts');
const { engineHealth } = await import('../src/workstation/statePoll.ts');
const { ui } = await import('../src/workstation/wsState.ts');
const { default: RaNodeDelayLine } = await import('../src/components/RaNodeDelayLine.vue');
const { default: RaNodeDelayList } = await import('../src/components/RaNodeDelayList.vue');
const { default: RaAppStatusBar } = await import('../src/components/RaAppStatusBar.vue');

/** One row as the app sends it. */
const raw = (id: string, own: number, waiting: number, isMeasured = true): Record<string, unknown> => ({
  node_id: id, own_ms: own, waiting_ms: waiting, computing_ms: 0.04, total_ms: own + waiting + 0.04, is_measured: isMeasured,
});
const ROWS = readNodeDelays([raw('gate', 20, 0), raw('denoise', 50, 20.67), raw('limiter', 1.6, 0)]);

beforeEach(() => {
  resetPage();
  Object.assign(engineHealth, { nodeDelays: ROWS, voiceDelayMs: 92.4 });
  ui.delayListOpen = false;
  setOffline(false);
});

test('a delay is short, and "about" stands where nothing was measured', () => {
  assert.deepEqual([0.04, 0.3, 1.64, 9.97, 70.7].map(shortMs), ['0', '0.3', '1.6', '10', '71']);
  assert.equal(nodeDelayText(ROWS[1]), '71 ms');
  assert.equal(nodeDelayText(readNodeDelays([raw('gate', 20, 0, false)])[0]), 'about 20 ms');
  assert.equal(delayPartsText(ROWS[1]), '50 own · 21 waiting · 0 computing');
});

test('an app that sends no list shows what it showed before', () => {
  assert.deepEqual(readNodeDelays(undefined), []);
  assert.deepEqual(readNodeDelays(null), []);
  engineHealth.nodeDelays = [];
  const bar = mountComponent(RaAppStatusBar);
  assert.equal(bar.page.find('#ra-voice-delay').tag, 'span');
  const line = mountComponent(RaNodeDelayLine, { type: 'denoise', adv: true });
  assert.equal(line.page.findAll('#ra-delay-line').length, 0);
  bar.unmount();
  line.unmount();
});

test('the total is the measured one, or the sum of the list while no sound runs', () => {
  assert.equal(totalDelayText(237, ROWS), '237 ms');
  assert.equal(totalDelayText(0, ROWS), 'about 92 ms');
  assert.equal(totalDelayText(0, []), NO_VALUE);
  assert.equal(totalDelayText(0, readNodeDelays([raw('hpf', 0, 0, false), raw('eq', 0, 0, false)])), '0 ms');
});

test('the dialog of a filter names its delay, its parts only in Advanced', () => {
  for (const adv of [false, true]) {
    const { page, unmount } = mountComponent(RaNodeDelayLine, { type: 'denoise', adv });
    assert.match(page.textContent, /^Estimated filter delay 71 ms/);
    assert.equal(page.textContent.includes('waiting'), adv);
    unmount();
  }
});

test('a click on Total delay opens the list, the longest delay first', () => {
  const bar = mountComponent(RaAppStatusBar);
  bar.page.find('#ra-voice-delay').fire('click');
  assert.equal(ui.delayListOpen, true);
  assert.deepEqual(longestFirst(ROWS).map((row) => row.nodeId), ['denoise', 'gate', 'limiter']);
  const list = mountComponent(RaNodeDelayList);
  assert.match(list.page.textContent, /AI Denoise 71 ms .*Noise Gate 20 ms .*Limiter 1.6 ms Total delay 92 ms/);
  bar.unmount();
  list.unmount();
});

test('the AI Denoise dialog names its delay once, in the line at the bottom', async () => {
  const { default: RaDenoiseLiveCard } = await import('../src/components/panels/RaDenoiseLiveCard.vue');
  const { denoiseStore } = await import('../src/workstation/denoiseStore.ts');
  const node = { health: 'running', message: '', infer_ms: 3, late_percent: 0, latency_ms: 71, reduction_db: 28 };
  denoiseStore.status = { devices: [], models: [], inworld: {}, npu: {}, node } as never;
  const { page, unmount } = mountComponent(RaDenoiseLiveCard, { adv: true, isMuted: false });
  assert.match(page.textContent, /Noise removed -28 dB/);
  assert.doesNotMatch(page.textContent, /delay/i);
  unmount();
  denoiseStore.status = null;
});
