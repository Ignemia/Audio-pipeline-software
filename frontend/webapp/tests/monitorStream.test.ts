// The live monitor from the network to the sound: split samples, both ways to play, the output device and the end.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import './appHarness.ts';

const { BrowserAudioMonitorPlayer } = await import('../src/audio/BrowserAudioMonitorPlayer.ts');
const { AecEchoTestBurstPlayer } = await import('../src/audio/AecEchoTestBurstPlayer.ts');

/** What the page did with the sound, in order. */
const log: string[] = [];
/** Samples sent to the worklet. */
const posted: number[] = [];
/** Buffers played without a worklet: when each starts and what is in it. */
const scheduled: Array<{ at: number; samples: number[] }> = [];
let hasWorklet = true;
let badSinks: string[] = [];
let sourceEnded: (() => void) | null = null;

/** A stage of the sound that only passes on. */
const stage = () => ({ type: '', frequency: { value: 0 }, gain: { value: 0 }, connect: () => {} });

/** The browser's sound without a device. */
class FakeContext {
  state = 'suspended';
  currentTime = 0;
  sampleRate = 48000;
  destination = {};
  sinkId = '';
  audioWorklet = hasWorklet ? { addModule: async () => {} } : undefined;
  createBiquadFilter = stage;
  createGain = stage;

  async resume(): Promise<void> {
    this.state = 'running';
  }

  async close(): Promise<void> {
    this.state = 'closed';
    log.push('closed');
  }

  async setSinkId(id: string): Promise<void> {
    if (badSinks.includes(id)) throw new Error('NotFoundError');
    this.sinkId = id;
    log.push(`sink ${id || 'default'}`);
  }

  createBuffer(_channels: number, length: number, rate: number): object {
    const data = new Float32Array(length);
    return { duration: length / rate, getChannelData: () => data };
  }

  createBufferSource(): object {
    const source = {
      buffer: null as { getChannelData(): Float32Array } | null,
      connect: () => {},
      start: (at = 0) => { scheduled.push({ at, samples: [...source.buffer!.getChannelData()].slice(0, 8) }); },
      stop: () => { log.push('burst stopped'); },
      set onended(run: (() => void) | null) { sourceEnded = run; },
    };
    return source;
  }
}

/** The page's end of the worklet. */
class FakeWorkletNode {
  port = {
    postMessage: (message: Float32Array | { type: string; sampleRate?: number }) => {
      if (message instanceof Float32Array) posted.push(...message);
      else log.push(message.sampleRate ? `${message.type} ${message.sampleRate}` : message.type);
    },
  };

  connect(): void {}
  disconnect(): void {}
}

const samples = Float32Array.from([0.5, -0.25, 0.125, 1, -1, 0.75]);
const bytes = new Uint8Array(samples.buffer);

/** The app's stream in these pieces; it stays open without `isEnded`. */
function serve(pieces: Uint8Array[], isEnded = true, rate = '44100'): void {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const piece of pieces) controller.enqueue(piece);
      if (isEnded) controller.close();
    },
  });
  globalThis.fetch = async () => new Response(body, { headers: { 'X-Audio-Sample-Rate': rate } });
}

/** Plays a stream to its end and gives the reason told. */
function playToEnd(player: InstanceType<typeof BrowserAudioMonitorPlayer>): Promise<string> {
  return new Promise((resolve, reject) => { player.start('/stream', resolve).catch(reject); });
}

let player = new BrowserAudioMonitorPlayer();

beforeEach(() => {
  Object.assign(window, { AudioContext: FakeContext });
  Object.assign(globalThis, { AudioWorkletNode: FakeWorkletNode });
  for (const list of [log, posted, scheduled]) list.length = 0;
  hasWorklet = true;
  badSinks = [];
  player = new BrowserAudioMonitorPlayer();
});

afterEach(async () => {
  await player.stop();
});

test('a sample split over two or three network packets arrives whole', async () => {
  serve([bytes.slice(0, 5), bytes.slice(5, 6), new Uint8Array(0), bytes.slice(6, 7), bytes.slice(7)]);
  assert.equal(await playToEnd(player), 'Monitor audio stream closed');
  assert.deepEqual(posted, [...samples]);
  assert.ok(log.includes('rate 44100'), 'the worklet knows the rate of the stream');
  assert.equal(player.isPlaying(), false);
});

test('a rate that no device has is not taken over', async () => {
  serve([bytes], true, '3');
  await playToEnd(player);
  assert.deepEqual(log.filter((entry) => entry.startsWith('rate')), []);
});

test('without a worklet the packets are played one after the other', async () => {
  hasWorklet = false;
  serve([bytes.slice(0, 12), bytes.slice(12)]);
  await playToEnd(player);
  assert.deepEqual(posted, []);
  assert.deepEqual(scheduled.map((buffer) => buffer.samples), [[0.5, -0.25, 0.125], [1, -1, 0.75]]);
  assert.equal(scheduled[0].at, BrowserAudioMonitorPlayer.JITTER_CUSHION_SEC);
  assert.ok(Math.abs(scheduled[1].at - scheduled[0].at - 3 / 44100) < 1e-9, 'no gap and no overlap');
});

test('a stopped monitor tells no end and closes the sound', async () => {
  serve([bytes], false);
  const reasons: string[] = [];
  await player.start('/stream', (reason) => reasons.push(reason));
  assert.equal(player.isPlaying(), true);
  await player.stop();
  assert.equal(player.isPlaying(), false);
  assert.equal(log.at(-1), 'closed');
  assert.deepEqual(reasons, []);
});

test('a second start replaces the first stream, which tells no end', async () => {
  const reasons: string[] = [];
  serve([], false);
  await player.start('/stream', () => reasons.push('first'));
  serve([bytes]);
  assert.equal(await playToEnd(player), 'Monitor audio stream closed');
  assert.deepEqual([posted, reasons], [[...samples], []]);
});

test('a browser without sound says so', async () => {
  Object.assign(window, { AudioContext: undefined });
  await assert.rejects(player.start('/stream'), /This browser cannot play sound/);
});

test('an output chosen before the start is used at the start', async () => {
  await player.setOutputDevice('id-headset');
  assert.deepEqual(log, []);
  await player.prepareAudioContext();
  assert.deepEqual(log, ['sink id-headset']);
  assert.equal(player.getOutputDevice(), 'id-headset');
});

test('an output that cannot be opened plays on the default one, told once', async () => {
  const told: string[] = [];
  player.setSinkFallbackHandler((id) => told.push(id));
  await player.prepareAudioContext();
  badSinks = ['id-gone'];
  assert.equal(await player.setOutputDevice('id-gone'), false);
  assert.equal(await player.setOutputDevice('id-gone'), false);
  assert.deepEqual(told, ['id-gone']);
  assert.equal(player.getOutputDevice(), '');
  assert.equal(await player.setOutputDevice('id-headset'), true);
  assert.equal(player.getOutputDevice(), 'id-headset');
  await player.setOutputDevice('id-gone');
  assert.deepEqual(told, ['id-gone', 'id-gone'], 'a new choice of it is told again');
});

test('of two quick choices the last one wins and the first tells no failure', async () => {
  const told: string[] = [];
  player.setSinkFallbackHandler((id) => told.push(id));
  await player.prepareAudioContext();
  badSinks = ['id-gone'];
  await Promise.all([player.setOutputDevice('id-gone'), player.setOutputDevice('id-headset')]);
  assert.equal(player.getOutputDevice(), 'id-headset');
  assert.deepEqual(told, []);
});

test('the echo test pauses the monitor and lets it go on after the last sample', async () => {
  const told: string[] = [];
  const burst = new AecEchoTestBurstPlayer({
    isMonitorPlaying: () => true,
    pauseMonitor: async () => { told.push('pause'); },
    resumeMonitorIfAllowed: async () => { told.push('resume'); },
    onBurstStateChange: (playing: boolean) => { told.push(playing ? 'plays' : 'ends'); },
  } as unknown as ConstructorParameters<typeof AecEchoTestBurstPlayer>[0]);
  assert.equal(await burst.toggle(), true);
  assert.deepEqual(told, ['pause', 'plays']);
  assert.equal(scheduled.length, 1);
  sourceEnded?.();
  await new Promise((done) => { setImmediate(done); });
  assert.deepEqual(told, ['pause', 'plays', 'ends', 'resume']);
  await burst.toggle();
  assert.equal(await burst.toggle(), false, 'a second press stops it');
  assert.equal(burst.isPlaying(), false);
  assert.deepEqual(log.slice(-2), ['burst stopped', 'closed'], 'the sound device is free again');
});
