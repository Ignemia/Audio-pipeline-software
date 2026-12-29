// The Monitor and Rec A/B buttons: on, off, refused, no answer, and a stream that ends by itself.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, REFUSAL, resetPage, sentTo, writes } from './appHarness.ts';
import { playerCalls, playerFaults, type BrowserAudioMonitorPlayer } from './fakePlayers.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { globalState, reviewHref, ui } = await import('../src/workstation/wsState.ts');
const { outputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { burstPlayer, liveMonitor, monitorButton, player, toggleMonitor } = await import('../src/workstation/wsTransport.ts');
const { recording, recordLabel, toggleRecord } = await import('../src/workstation/abRecording.ts');
const { API_PATHS } = await import('../src/constants/apiPaths.ts');
const { MONITOR_BUTTON_LOOKS } = await import('../src/constants/monitorOutput.ts');

const MONITOR = `POST ${API_PATHS.monitor}`;
const START = `POST ${API_PATHS.recordings}/start`;
const STOP = `POST ${API_PATHS.recordings}/stop`;
const fakePlayer = player as unknown as BrowserAudioMonitorPlayer;

/** The page's repeated timers; a test runs them itself. */
const timers = new Map<number, () => void>();
let lastTimer = 0;
Object.assign(window, {
  setInterval: (run: () => void) => {
    timers.set(++lastTimer, run);
    return lastTimer;
  },
  clearInterval: (id: number) => timers.delete(id),
});

beforeEach(async () => {
  await player.stop();
  resetPage();
  connection.online = true;
  liveMonitor.monitorEnabled = false;
  recording.isRecording = false;
  recording.recLabel = '';
  timers.clear();
  liveMonitor.playerPlaying = false;
  outputRouting.monitorTarget = 'browser';
  globalState.buffer = '256';
  ui.toast.message = '';
});

test('on tells the app, plays the stream it names and lights the button', async () => {
  answers[MONITOR] = { data: { monitor_enabled: true, stream_url: '/api/audio/other' } };
  assert.equal(await toggleMonitor(), true);
  assert.deepEqual(sentTo(MONITOR), [{ enabled: true }]);
  assert.deepEqual(playerCalls, ['buffer 256', 'prepare', 'start /api/audio/other']);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.on);
  assert.match(ui.toast.message, /hear yourself through/);
});

test('the second click switches it off again', async () => {
  await toggleMonitor();
  playerCalls.length = 0;
  assert.equal(await toggleMonitor(), true);
  assert.deepEqual(sentTo(MONITOR), [{ enabled: true }, { enabled: false }]);
  assert.deepEqual(playerCalls, ['stop']);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.off);
  assert.equal(ui.toast.message, 'You no longer hear yourself');
});

test('a monitor left on by the app is started by a click, not switched off', async () => {
  liveMonitor.monitorEnabled = true; // as after a reload: a page may only play after a click
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.waiting);
  await toggleMonitor();
  assert.deepEqual(sentTo(MONITOR), [{ enabled: true }]);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.on);
});

for (const [name, answer, reason] of [
  ['refused', { isRefused: true }, REFUSAL],
  ['unanswered', { isLost: true }, 'The app does not answer.'],
] as const) {
  test(`${name}: nothing plays, the button stays off and the reason is shown`, async () => {
    answers[MONITOR] = answer;
    assert.equal(await toggleMonitor(), false);
    assert.equal(player.isPlaying(), false);
    assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.off);
    assert.equal(ui.toast.message, `Live monitoring could not be started. ${reason}`);
    assert.equal(ui.toast.variant, 'error');
  });
}

test('without the app nothing is sent and no sound is opened', async () => {
  connection.online = false;
  assert.equal(await toggleMonitor(), false);
  assert.equal(await toggleRecord(), false);
  assert.deepEqual([writes(), playerCalls], [[], []]);
});

test('a browser that cannot play says so', async () => {
  playerFaults.cannotStart = 'No sound output.';
  assert.equal(await toggleMonitor(), false);
  assert.equal(ui.toast.message, 'Live monitoring could not be started. No sound output.');
  assert.notEqual(monitorButton.value, MONITOR_BUTTON_LOOKS.on);
});

test('the monitor of the app itself opens no sound in the page', async () => {
  outputRouting.monitorTarget = 'hardware';
  assert.equal(await toggleMonitor(), true);
  assert.deepEqual(playerCalls, []);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.server);
  assert.equal(await toggleMonitor(), true);
  assert.deepEqual(sentTo(MONITOR), [{ enabled: true }, { enabled: false }]);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.off);
});

test('a stream that ends by itself switches the button off and says why', async () => {
  await toggleMonitor();
  fakePlayer.endStream('Monitor stream HTTP 503');
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.off);
  assert.equal(ui.toast.message, 'You no longer hear yourself. Monitor stream HTTP 503');
});

test('the echo test and the monitor share the speakers', async () => {
  await toggleMonitor();
  assert.equal(await burstPlayer.toggle(), true);
  assert.equal(liveMonitor.burstPlaying, true);
  assert.equal(await burstPlayer.toggle(), false);
  assert.equal(liveMonitor.burstPlaying, false);
});

test('a recording counts its time and ends with a link to the take', async () => {
  let nowMs = 1_000_000;
  const realNow = Date.now;
  Date.now = () => nowMs;
  try {
    answers[START] = { data: { recording_id: 'rec_7', audition: { mode: 'output', selected_node_ids: ['output'] } } };
    answers[STOP] = { data: { recording_id: 'rec_7', duration_sec: 65.04, audition_mode: 'output', selected_node_ids: ['output'] } };
    answers[`GET ${API_PATHS.recordings}`] = { data: { count: 4 } };
    assert.equal(recordLabel.value, 'Rec A/B');
    assert.equal(await toggleRecord(), true);
    assert.equal(recording.isRecording, true);
    assert.equal(ui.toast.message, '⏺ Recording: microphone and Master Output');
    assert.equal(recordLabel.value, 'Stop 0:00');
    nowMs += 65_400;
    assert.equal(timers.size, 1);
    for (const run of timers.values()) run();
    assert.equal(recordLabel.value, 'Stop 1:05');
    assert.equal(await toggleRecord(), true);
    assert.equal(timers.size, 0, 'the timer has stopped');
    assert.deepEqual([recording.isRecording, recording.recCount, recordLabel.value], [false, 4, 'Rec A/B']);
    assert.match(ui.toast.message, /^✓ Saved .+ \(65\.0s\)$/);
    assert.match(reviewHref.value, /rec_7/);
    assert.equal(ui.toast.link?.href, reviewHref.value);
  } finally {
    Date.now = realNow;
  }
});

test('a take that is not complete says why', async () => {
  const notice = 'It ends where the sample rate was changed.';
  answers[STOP] = { data: { recording_id: 'rec_8', duration_sec: 2, audition_mode: 'output', selected_node_ids: ['output'], notice } };
  await toggleRecord();
  assert.equal(await toggleRecord(), true);
  assert.ok(ui.toast.message.endsWith(`(2.0s). ${notice}`), ui.toast.message);
});

test('a recording that is refused does not start', async () => {
  answers[START] = { isRefused: true, message: 'The disk is full.' };
  assert.equal(await toggleRecord(), false);
  assert.deepEqual([recording.isRecording, timers.size], [false, 0]);
  assert.equal(ui.toast.message, 'The recording did not start. The disk is full.');
});

for (const [name, answer, message] of [
  ['refused', { isRefused: true }, `The recording was not saved properly. ${REFUSAL}`],
  ['unanswered', { isLost: true }, 'The recording could not be stopped. The app does not answer.'],
] as const) {
  test(`a stop that is ${name} says that something went wrong`, async () => {
    await toggleRecord();
    answers[STOP] = answer;
    assert.equal(await toggleRecord(), false);
    assert.equal(ui.toast.message, message);
    assert.equal(ui.toast.variant, 'error');
  });
}

test('the monitor keeps playing while a recording runs', async () => {
  await toggleMonitor();
  playerCalls.length = 0;
  await toggleRecord();
  await toggleRecord();
  assert.deepEqual(playerCalls, []);
  assert.equal(monitorButton.value, MONITOR_BUTTON_LOOKS.on);
});
