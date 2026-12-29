// The Rec A/B button tells what really runs: after a failure, after a reload, in a second tab, and when clicked twice.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, holdNext, resetPage, sentTo, settle } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { recording, recordLabel, toggleRecord } = await import('../src/workstation/abRecording.ts');
const { loadInitialState, pollServerState } = await import('../src/workstation/statePoll.ts');
const { ui } = await import('../src/workstation/wsState.ts');
const { API_PATHS } = await import('../src/constants/apiPaths.ts');

const START = `POST ${API_PATHS.recordings}/start`;
const STOP = `POST ${API_PATHS.recordings}/stop`;
const STATE = `GET ${API_PATHS.state}`;

const timers = new Map<number, () => void>();
let lastTimer = 0;
let nowMs = 1_000_000;
Date.now = () => nowMs;
Object.assign(window, {
  setInterval: (run: () => void) => {
    timers.set(++lastTimer, run);
    return lastTimer;
  },
  clearInterval: (id: number) => timers.delete(id),
});

/** Let time pass; the page's repeated timers run at its end. */
function pass(ms: number): void {
  nowMs += ms;
  for (const run of timers.values()) run();
}

/** What the app says about its recording from now on. */
function appRecords(isRecording: boolean, seconds = 0): void {
  answers[STATE] = { data: { is_recording: isRecording, recording_sec: seconds } };
}

beforeEach(async () => {
  resetPage();
  connection.online = true;
  appRecords(false);
  await loadInitialState();
  await settle();
  assert.deepEqual([recording.isRecording, timers.size], [false, 0]);
});

for (const [name, answer] of [['refused', { isRefused: true }], ['unanswered', { isLost: true }]] as const) {
  test(`after a stop that is ${name} the button still offers Stop while the app records`, async () => {
    await toggleRecord();
    answers[STOP] = answer;
    appRecords(true, 3);
    assert.equal(await toggleRecord(), false);
    assert.equal(ui.toast.variant, 'error');
    pass(4000);
    assert.equal(recordLabel.value, 'Stop 0:04');
    delete answers[STOP];
    assert.equal(await toggleRecord(), true, 'the next click stops it');
    assert.equal(recordLabel.value, 'Rec A/B');
  });

  test(`after a stop that is ${name} and a recording that has ended the button offers a new one`, async () => {
    await toggleRecord();
    answers[STOP] = answer;
    await toggleRecord();
    assert.deepEqual([recordLabel.value, timers.size], ['Rec A/B', 0]);
  });

  test(`after a start that is ${name} the button offers Stop when a recording runs`, async () => {
    answers[START] = answer;
    appRecords(true, 12);
    assert.equal(await toggleRecord(), false);
    assert.equal(recordLabel.value, 'Stop 0:12');
  });
}

test('while nothing answers, the button keeps what it shows', async () => {
  await toggleRecord();
  answers[STOP] = { isLost: true };
  answers[STATE] = { isLost: true };
  await toggleRecord();
  assert.equal(recordLabel.value, 'Stop 0:00');
});

test('a page opened during a recording counts on from what is recorded', async () => {
  appRecords(true, 61.5);
  await loadInitialState();
  assert.equal(recordLabel.value, 'Stop 1:01');
  pass(1000);
  assert.equal(recordLabel.value, 'Stop 1:02');
});

test('a second click before the answer sends nothing', async () => {
  const release = holdNext(START);
  const first = toggleRecord();
  assert.equal(await toggleRecord(), false);
  release();
  assert.equal(await first, true);
  assert.equal(sentTo(START).length, 1);
  assert.equal(recording.isRecording, true);
});

test('a recording started or stopped in another tab shows here with the next poll', async () => {
  appRecords(true, 5);
  await pollServerState();
  assert.equal(recordLabel.value, 'Stop 0:05');
  pass(3000);
  appRecords(true, 7);
  await pollServerState();
  assert.equal(recordLabel.value, 'Stop 0:08', 'a time that is shown does not jump');
  appRecords(false);
  await pollServerState();
  assert.deepEqual([recordLabel.value, timers.size], ['Rec A/B', 0]);
});

test('a poll asked before the click does not switch the button back', async () => {
  const release = holdNext(STATE);
  const poll = pollServerState();
  await toggleRecord();
  release({ data: { is_recording: false } });
  await poll;
  assert.equal(recording.isRecording, true);
});
