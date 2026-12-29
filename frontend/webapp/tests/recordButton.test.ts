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

const ENDED = { recording_id: 'rec_1', duration_sec: 3.2, audition_label: 'Master Output', notice: 'It ends where the microphone stopped.' };
const TAKES = `GET ${API_PATHS.recordings}`;

/** The app has ended the recording by itself and saved it. */
function appEndsRecording(): void {
  appRecords(false);
  answers[TAKES] = { data: { count: recording.recCount + 1, recordings: [ENDED] } };
}

test('a recording that the app ended says why and offers the take', async () => {
  await toggleRecord();
  appEndsRecording();
  await pollServerState();
  await settle();
  assert.equal(recordLabel.value, 'Rec A/B');
  assert.match(ui.toast.message, /^✓ Saved .* \(3\.2s\)\. It ends where the microphone stopped\.$/);
  assert.equal(ui.toast.link?.href, '#compare?id=rec_1');
});

test('a stop that comes just after the app ended the recording is no failure', async () => {
  await toggleRecord();
  appEndsRecording();
  answers[STOP] = { isRefused: true, message: 'No active recording to stop' };
  assert.equal(await toggleRecord(), true);
  assert.equal(ui.toast.variant, 'success');
  assert.match(ui.toast.message, /microphone stopped/);
});

test('a stop just after another tab stopped the recording offers that take, which has no reason', async () => {
  await toggleRecord();
  appEndsRecording();
  answers[TAKES].data!.recordings = [{ ...ENDED, notice: undefined }];
  answers[STOP] = { isRefused: true, message: 'No active recording to stop' };
  assert.equal(await toggleRecord(), true);
  assert.match(ui.toast.message, /^✓ Saved .* \(3\.2s\)$/);
});

test('a recording that ended is not called unsaved when the list of recordings cannot be read', async () => {
  await toggleRecord();
  answers[STOP] = { isRefused: true, message: 'No active recording to stop' };
  answers[TAKES] = { isLost: true };
  assert.equal(await toggleRecord(), false);
  assert.match(ui.toast.message, /^The recording has ended, but the list of recordings could not be read\./);
});

test('a recording stopped in another tab is offered only there', async () => {
  await toggleRecord();
  appEndsRecording();
  answers[TAKES].data!.recordings = [{ ...ENDED, notice: undefined }];
  ui.toast.message = '';
  await pollServerState();
  await settle();
  assert.equal(ui.toast.message, '');
});

/** The disk stalls: the recording has ended, but is not saved yet. */
function appStillSaves(): void {
  answers[STATE] = { data: { is_recording: false, recording_sec: 0, recorder_status: 'FINALIZING' } };
}

test('a take that a slow disk held back is offered once it is saved', async () => {
  await toggleRecord();
  appStillSaves();
  answers[STOP] = { isRefused: true, message: 'The disk does not answer' };
  assert.equal(await toggleRecord(), false);
  assert.match(ui.toast.message, /The disk does not answer/);
  await pollServerState();
  await settle();
  assert.equal(ui.toast.variant, 'error', 'nothing new while the disk is busy');
  appRecords(false);
  answers[TAKES] = { data: { count: recording.recCount + 1, recordings: [{ ...ENDED, notice: undefined }] } };
  await pollServerState();
  await settle();
  assert.match(ui.toast.message, /^✓ Saved .* \(3\.2s\)$/);
});

test('a recording that the app ended on a slow disk says so, and also when it is never listed', async () => {
  await toggleRecord();
  appStillSaves();
  await pollServerState();
  assert.match(ui.toast.message, /slow to save it/);
  appRecords(false);
  await pollServerState();
  await settle();
  assert.match(ui.toast.message, /could not be listed/);
});

test('a poll asked before the click does not switch the button back', async () => {
  const release = holdNext(STATE);
  const poll = pollServerState();
  await toggleRecord();
  release({ data: { is_recording: false } });
  await poll;
  assert.equal(recording.isRecording, true);
});
