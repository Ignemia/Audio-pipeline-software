// The test sound of the echo canceller: its samples, and quick clicks while the monitor plays.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { AecEchoTestBurstPlayer as Burst } from '../src/audio/AecEchoTestBurstPlayer.ts';

/** A node of the sound graph that only takes what it is given. */
const fakeNode = (): object => ({ frequency: {}, gain: {}, connect: () => {} });

/** An audio context without sound that remembers what was started and stopped. */
class FakeContext {
  static started = 0;
  static stopped = 0;
  static open = 0;
  state = 'running';
  sampleRate = 100;
  constructor() {
    FakeContext.open += 1;
  }
  createBuffer(_channels: number, length: number): object {
    return { getChannelData: () => new Float32Array(length) };
  }
  createBufferSource(): object {
    return { ...fakeNode(), start: () => { FakeContext.started += 1; }, stop: () => { FakeContext.stopped += 1; } };
  }
  createBiquadFilter = fakeNode;
  createGain = fakeNode;
  async close(): Promise<void> {
    FakeContext.open -= 1;
  }
}

let isMonitorOn = true;
let monitorCalls: string[] = [];
let shown: boolean[] = [];
const player = (): Burst => new Burst({
  isMonitorPlaying: () => isMonitorOn,
  pauseMonitor: async () => {
    monitorCalls.push('pause');
    await new Promise((done) => { setImmediate(done); });
    isMonitorOn = false;
  },
  resumeMonitorIfAllowed: async () => {
    monitorCalls.push('resume');
    isMonitorOn = true;
  },
  onBurstStateChange: (isPlaying) => void shown.push(isPlaying),
});

beforeEach(() => {
  Object.assign(globalThis, { window: { AudioContext: FakeContext, setTimeout: () => 1, clearTimeout: () => {} } });
  Object.assign(FakeContext, { started: 0, stopped: 0, open: 0 });
  isMonitorOn = true;
  monitorCalls = [];
  shown = [];
});

test('the burst lasts its time, stays below its level and fades out', () => {
  const samples = Burst.renderBurst(48000);
  assert.equal(samples.length, 48000 * Burst.DURATION_SEC);
  assert.equal(samples[0], 0);
  assert.ok(samples.every((value) => Math.abs(value) <= Burst.SIGNAL_LEVEL + 1e-6));
  assert.ok(Math.abs(samples[samples.length - 1]) < 0.001);
  assert.ok(samples.slice(48000, 49000).some((value) => value !== 0));
});

test('a test sound pauses the monitor, and its end gives the sound device back', async () => {
  const burst = player();
  assert.equal(await burst.toggle(), true);
  assert.deepEqual([FakeContext.started, FakeContext.open, isMonitorOn], [1, 1, false]);
  assert.equal(await burst.toggle(), false);
  assert.deepEqual([FakeContext.stopped, FakeContext.open, isMonitorOn], [1, 0, true]);
});

test('a double click starts no second sound and leaves the monitor playing', async () => {
  const burst = player();
  const first = burst.toggle();
  await Promise.resolve().then(() => {}); // the monitor is being paused now
  assert.deepEqual(monitorCalls, ['pause']);
  await Promise.all([first, burst.toggle()]);
  assert.deepEqual([FakeContext.started, FakeContext.open], [0, 0]);
  assert.deepEqual(monitorCalls, ['pause', 'resume']);
  assert.deepEqual([burst.isPlaying(), isMonitorOn, shown.at(-1)], [false, true, false]);
});

test('a third quick click plays one sound, and its end resumes the monitor', async () => {
  const burst = player();
  await Promise.all([burst.toggle(), burst.toggle(), burst.toggle()]);
  assert.deepEqual([FakeContext.started, isMonitorOn, burst.isPlaying()], [1, false, true]);
  await burst.stop();
  assert.deepEqual([isMonitorOn, FakeContext.open], [true, 0]);
});

test('a browser that cannot make a sound leaves the button off', async () => {
  Object.assign(globalThis, { window: { setTimeout: () => 1, clearTimeout: () => {} } });
  const burst = player();
  assert.equal(await burst.toggle(), false);
  assert.deepEqual([burst.isPlaying(), shown.includes(true)], [false, false]);
});
