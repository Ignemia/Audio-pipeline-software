// The sound code of the live monitor, run block by block without a sound device.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { RING_PROCESSOR_NAME, ringOptions } = await import('../src/audio/monitorRingNode.ts');
const constants = await import('../src/constants/audioConstants.ts');
const { MONITOR_MIN_MAX_QUEUED_SAMPLES: MAX_QUEUED, MONITOR_MIN_QUEUED_SAMPLES: PRIME, MONITOR_STARVED_FADE: FADE } = constants;

const CODE = readFileSync(new URL('../src/audio/MonitorRingProcessor.js', import.meta.url), 'utf8');
const RATE = 48000;
const BLOCK = 128;

/** The part of the worklet that the browser uses. */
interface Processor {
  port: { onmessage: (ev: { data: unknown }) => void };
  process(inputs: Float32Array[][], outputs: Float32Array[][]): boolean;
}

/** One running worklet at a device rate. */
class Worklet {
  private readonly processor: Processor;

  constructor(deviceRate = RATE, engineBufferSize = BLOCK) {
    let made: (new (options: object) => Processor) | null = null;
    const register = (name: string, processor: new (options: object) => Processor): void => {
      assert.equal(name, RING_PROCESSOR_NAME);
      made = processor;
    };
    const base = class { port = {}; };
    new Function('AudioWorkletProcessor', 'registerProcessor', 'sampleRate', CODE)(base, register, deviceRate);
    this.processor = new made!({ processorOptions: ringOptions(deviceRate, engineBufferSize) });
  }

  /** Send a message of the page, or samples. */
  send(data: unknown): void {
    this.processor.port.onmessage({ data });
  }

  /** The next samples of the speakers. */
  play(samples = BLOCK): number[] {
    const played: number[] = [];
    for (let at = 0; at < samples; at += BLOCK) {
      const out = new Float32Array(BLOCK);
      assert.equal(this.processor.process([], [[out]]), true, 'the worklet stays alive');
      played.push(...out);
    }
    return played;
  }
}

/** The numbers from `start` on, so that a lost or repeated sample shows. */
const count = (start: number, length: number): Float32Array => Float32Array.from({ length }, (_, at) => start + at);

test('nothing plays until enough sound waits, then every sample plays once and in order', () => {
  const worklet = new Worklet();
  worklet.send(count(1, PRIME - 1));
  assert.deepEqual(worklet.play(), new Array(BLOCK).fill(0));
  worklet.send(count(PRIME, 1));
  assert.deepEqual(worklet.play(PRIME), [...count(1, PRIME)]);
});

test('the wait grows with the block size of the app', () => {
  const worklet = new Worklet(RATE, 1024);
  worklet.send(count(1, 1023));
  assert.equal(worklet.play()[0], 0);
  worklet.send(count(1024, 1));
  assert.equal(worklet.play()[0], 1);
  const told = new Worklet();
  told.send({ type: 'bufferSize', bufferSize: 1024 });
  told.send(count(1, 1023));
  assert.equal(told.play()[0], 0);
});

test('too much waiting sound is skipped down to the shortest wait, so the delay does not grow', () => {
  const worklet = new Worklet();
  worklet.send(count(1, MAX_QUEUED));
  worklet.send(count(MAX_QUEUED + 1, 1));
  assert.equal(worklet.play()[0], MAX_QUEUED + 2 - PRIME, 'the newest sound that is the shortest wait long');
});

test('more sound than fits at once leaves the newest', () => {
  const worklet = new Worklet();
  for (let start = 1; start < 200000; start += 40000) worklet.send(count(start, 40000));
  assert.deepEqual(worklet.play(PRIME), [...count(200001 - PRIME, PRIME)]);
});

test('without new sound the last sample fades out, and playing waits again', () => {
  const worklet = new Worklet();
  worklet.send(new Float32Array(PRIME).fill(0.5));
  worklet.play(PRIME);
  const faded = worklet.play();
  assert.ok(Math.abs(faded[0] - 0.5 * FADE) < 1e-6);
  for (let at = 1; at < faded.length; at++) assert.ok(faded[at] < faded[at - 1], 'no jump, which would click');
  worklet.send(count(1, PRIME - 1));
  assert.ok(worklet.play()[0] < 0.01, 'one late packet does not start it');
  worklet.send(count(PRIME, 1));
  assert.equal(worklet.play()[0], 1);
});

test('sound that ends inside a block plays to its end and fades from there', () => {
  const worklet = new Worklet();
  worklet.send(new Float32Array(PRIME + 28).fill(0.25));
  worklet.play(PRIME);
  const last = worklet.play();
  assert.deepEqual(last.slice(0, 28), new Array(28).fill(0.25));
  assert.ok(Math.abs(last[28] - 0.25 * FADE) < 1e-6);
});

test('a new start forgets the old sound', () => {
  const worklet = new Worklet();
  worklet.send(new Float32Array(PRIME).fill(0.5));
  worklet.play();
  worklet.send({ type: 'reset' });
  assert.deepEqual(worklet.play(), new Array(BLOCK).fill(0));
});

for (const [streamRate, deviceRate] of [[44100, 48000], [48000, 44100], [16000, 48000], [96000, 48000]]) {
  test(`a stream of ${streamRate} Hz keeps its pitch on a ${deviceRate} Hz device`, () => {
    const worklet = new Worklet(deviceRate);
    worklet.send({ type: 'rate', sampleRate: streamRate });
    worklet.send(count(0, MAX_QUEUED));
    const played = worklet.play(512);
    const step = streamRate / deviceRate;
    played.forEach((value, at) => assert.ok(Math.abs(value - at * step) < 1e-2, `sample ${at}: ${value}`));
  });
}

test('a message that is no sound changes nothing', () => {
  const worklet = new Worklet();
  for (const odd of [null, {}, { samples: 'x' }, new Float32Array(0), { type: 'rate', sampleRate: NaN }, { type: 'bufferSize', bufferSize: 0 }]) worklet.send(odd);
  worklet.send(count(1, PRIME));
  assert.equal(worklet.play()[0], 1);
});
