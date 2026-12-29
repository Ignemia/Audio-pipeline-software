// Switches and saves of one node dialog, while the app is slow to answer or refuses (KD-038, 048, 051, 058).
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, resetPage, sentTo, settle, writes } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { nodeStates, popup, ui } = await import('../src/workstation/wsState.ts');
const { applyNodePopup, applyPopupToggle, cancelNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { PREVIEW_DEBOUNCE_MS } = await import('../src/constants/pollingConstants.ts');
const { syncNodeParams } = await import('../src/workstation/nodeParamQueue.ts');

const GATE = 'PUT /api/nodes/gate';

/** One value of the gate in each request, in the order they were sent. */
const sentValues = (key: string): unknown[] => sentTo(GATE).map((body) => (body.params as Record<string, unknown>)[key]);
const previews = (): unknown[] => sentTo(GATE).map((body) => body.preview);

/** Wait until a preview that was scheduled has gone out. */
async function previewSent(): Promise<void> {
  await new Promise((done) => setTimeout(done, PREVIEW_DEBOUNCE_MS * 2));
  await settle();
}

beforeEach(async () => {
  cancelNodePopup();
  await settle();
  resetPage();
  connection.online = true;
  Object.assign(nodeStates.gate, { mode: 'adv', thresh: -48, detectMode: 'RMS', sidechainEnabled: true, autoFloorMargin: true });
  openNodePopup('gate');
});

test('a refused switch undoes only itself, and the next one is sent without it', async () => {
  const answerFirst = holdNext(GATE);
  applyPopupToggle('detectMode', 'Peak');
  applyPopupToggle('sidechainEnabled', false);
  await settle();
  assert.deepEqual(sentValues('detectMode'), ['Peak'], 'the second switch waits for the first answer');
  answerFirst({ isRefused: true });
  await settle();
  assert.equal(popup.tempState?.detectMode, 'RMS');
  assert.equal(popup.tempState?.sidechainEnabled, false);
  assert.deepEqual(sentValues('detectMode'), ['Peak', 'RMS']);
  assert.deepEqual(sentValues('sidechainEnabled'), [true, false]);
});

test('a switch that still waits is not sent together with the one before it', async () => {
  const answerFirst = holdNext(GATE);
  applyPopupToggle('detectMode', 'Peak');
  await settle();
  const answerSecond = holdNext(GATE);
  applyPopupToggle('sidechainEnabled', false);
  applyPopupToggle('autoFloorMargin', false);
  answerFirst();
  await settle();
  assert.deepEqual(sentValues('autoFloorMargin'), [true, true]);
  answerSecond({ isRefused: true });
  await settle();
  assert.deepEqual(sentValues('sidechainEnabled'), [true, false, true]);
  assert.deepEqual([popup.tempState?.detectMode, popup.tempState?.autoFloorMargin], ['Peak', false]);
});

test('of two quick clicks on one switch the refused last one goes back to the accepted one', async () => {
  const answerFirst = holdNext(GATE);
  applyPopupToggle('detectMode', 'Peak');
  await settle();
  const answerSecond = holdNext(GATE);
  applyPopupToggle('detectMode', 'RMS');
  answerFirst();
  await settle();
  answerSecond({ isRefused: true });
  await settle();
  assert.equal(popup.tempState?.detectMode, 'Peak');
});

test('a value changed while a refused switch waited is sent again without that switch', async () => {
  const answerFirst = holdNext(GATE);
  applyPopupToggle('detectMode', 'Peak');
  await settle();
  popup.tempState!.thresh = -30;
  answerFirst({ isRefused: true });
  await previewSent();
  assert.deepEqual([sentValues('thresh').at(-1), sentValues('detectMode').at(-1)], [-30, 'RMS']);
});

test('OK waits for every open switch, also one clicked after it, and saves only accepted ones', async () => {
  const answerFirst = holdNext(GATE);
  const answerSecond = holdNext(GATE);
  applyPopupToggle('detectMode', 'Peak');
  await settle();
  applyNodePopup();
  applyPopupToggle('sidechainEnabled', false);
  await settle();
  assert.equal(popup.nodeType, 'gate', 'the dialog stays open while an answer is missing');
  answerFirst({ isRefused: true });
  await settle();
  assert.equal(popup.nodeType, 'gate');
  answerSecond();
  await settle();
  assert.equal(popup.nodeType, null);
  assert.deepEqual(previews(), [true, true, false]);
  assert.deepEqual([sentValues('detectMode').at(-1), sentValues('sidechainEnabled').at(-1)], ['RMS', false]);
  assert.deepEqual([nodeStates.gate.detectMode, nodeStates.gate.sidechainEnabled], ['RMS', false]);
});

test('Cancel drops the switches that were not sent yet and puts the old values back last', async () => {
  const answerFirst = holdNext(GATE);
  applyPopupToggle('detectMode', 'Peak');
  applyPopupToggle('sidechainEnabled', false);
  await settle();
  cancelNodePopup();
  answerFirst();
  await previewSent();
  assert.deepEqual(sentValues('detectMode'), ['Peak', 'RMS']);
  assert.deepEqual(sentValues('sidechainEnabled'), [true, true]);
});

test('two saves of one node go out in call order when the first answer is slow', async () => {
  const answerFirst = holdNext(GATE);
  const first = syncNodeParams('gate', { ...nodeStates.gate, thresh: -20 });
  const second = syncNodeParams('gate', { ...nodeStates.gate, thresh: -10 });
  const other = syncNodeParams('hpf', nodeStates.hpf);
  assert.equal(await other, true, 'another node does not wait');
  assert.deepEqual(sentValues('thresh'), [-20]);
  answerFirst({ isRefused: true });
  assert.deepEqual(await Promise.all([first, second]), [false, true]);
  assert.deepEqual(sentValues('thresh'), [-20, -10]);
});

test('switching the echo canceller sends only the node; the app decides about the speaker capture', async () => {
  cancelNodePopup();
  await settle();
  openNodePopup('aec');
  await settle();
  resetPage();
  applyPopupToggle('cancelSpeakerLoop', false);
  applyPopupToggle('cancelSpeakerLoop', true);
  await settle();
  assert.deepEqual(writes().map(({ method, path }) => `${method} ${path}`), ['PUT /api/nodes/aec', 'PUT /api/nodes/aec']);
});

test('what failed beside a change is told once, and again after it was fine', async () => {
  const warning = 'The speakers cannot be captured.';
  const told: string[] = [];
  for (const data of [{ warning }, { warning }, {}, { warning }]) {
    ui.toast.message = '';
    answers['PUT /api/nodes/aec'] = { data };
    assert.equal(await syncNodeParams('aec', nodeStates.aec, true), true, 'the change itself is in use');
    told.push(ui.toast.message);
  }
  assert.deepEqual(told, [warning, '', '', warning]);
});

test('a save that never gets an answer does not stop the next one', async () => {
  answers[GATE] = { isLost: true };
  const first = syncNodeParams('gate', nodeStates.gate);
  await settle();
  delete answers[GATE];
  assert.deepEqual([await first, await syncNodeParams('gate', nodeStates.gate)], [false, true]);
});

test('a refused limiter reaction takes all its times back with it', async () => {
  const { setLimiterReaction } = await import('../src/workstation/limiterDialog.ts');
  cancelNodePopup();
  Object.assign(nodeStates.limiter, { mode: 'basic', reactionMode: 'smooth', release: 75, lookahead: 3, holdMs: 1 });
  openNodePopup('limiter');
  await settle();
  const answer = holdNext('PUT /api/nodes/limiter');
  setLimiterReaction('fast');
  await settle();
  answer({ isRefused: true });
  await settle();
  const shown = popup.tempState;
  assert.deepEqual([shown?.reactionMode, shown?.release, shown?.lookahead, shown?.holdMs], ['smooth', 75, 3, 1]);
});
