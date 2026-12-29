// Failures nobody would notice: the places of the cards, the window size, a closed first question, a lost measurement answer.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, REFUSAL, resetPage, sentTo, settle } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { nodeStates, ui } = await import('../src/workstation/wsState.ts');
const { autoArrangeNodes } = await import('../src/workstation/wsGraph.ts');
const { setWindowSize } = await import('../src/workstation/windowLayout.ts');
const { applyProfile, profileStore, skipProfiles } = await import('../src/workstation/profilesStore.ts');
const { calibrateGateRoomFloor } = await import('../src/workstation/gateCalibration.ts');

const LAYOUT = 'PUT /api/layout';
const PROFILE = 'POST /api/profiles/apply';
const GATE = 'GET /api/nodes/gate';
const FAILURES = [
  ['refused', { isRefused: true }, REFUSAL],
  ['unanswered', { isLost: true }, 'The app does not answer.'],
] as const;

beforeEach(() => {
  resetPage();
  connection.online = true;
  connection.isHydrating = false;
  Object.assign(profileStore, { open: true, busy: false, current: '' });
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
});

for (const [name, answer, reason] of FAILURES) {
  test(`card places and a window size whose save is ${name} are told`, async () => {
    answers[LAYOUT] = answer;
    autoArrangeNodes();
    await settle();
    assert.equal(ui.toast.message, `The card places were not saved. ${reason}`);
    setWindowSize(1100, 700);
    await settle();
    assert.equal(ui.toast.message, `The window size was not saved. ${reason}`);
    assert.equal(ui.toast.variant, 'error');
  });

  test(`a closed question that is ${name} says that it comes back`, async () => {
    answers[PROFILE] = answer;
    assert.equal(await skipProfiles(), false);
    assert.equal(ui.toast.message, `Your answer was not saved, so the question comes back at the next start. ${reason}`);
    assert.deepEqual([profileStore.open, profileStore.current], [false, '']);
  });
}

test('a layout that is saved says nothing', async () => {
  autoArrangeNodes();
  await settle();
  assert.deepEqual([sentTo(LAYOUT).length, ui.toast.message], [1, '']);
});

test('nothing is saved while the page takes over what the app holds', async () => {
  connection.isHydrating = true;
  autoArrangeNodes();
  setWindowSize(1200, 800);
  await settle();
  assert.deepEqual(sentTo(LAYOUT), []);
});

test('closing the question while a profile is being applied does not send "skipped"', async () => {
  const release = holdNext(PROFILE);
  const applied = applyProfile('meetings', false);
  assert.equal(await skipProfiles(), true);
  assert.equal(profileStore.open, false);
  release();
  await applied;
  assert.deepEqual(sentTo(PROFILE), [{ profile: 'meetings', earbuds: false }]);
});

test('one lost answer does not end a room calibration', async () => {
  const realTimeout = window.setTimeout;
  window.setTimeout = ((run: () => void) => setImmediate(run)) as unknown as typeof window.setTimeout; // no real wait
  try {
    answers[GATE] = { data: { params: { thresh: -44 }, telemetry: { custom_metrics: { calibration_result: 'DONE' } } } };
    const release = holdNext(GATE);
    const calibrated = calibrateGateRoomFloor();
    await settle();
    release({ isLost: true });
    assert.equal(await calibrated, true);
    assert.equal(nodeStates.gate.thresh, -44);
  } finally {
    window.setTimeout = realTimeout;
  }
});
