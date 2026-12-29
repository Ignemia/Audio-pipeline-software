// The waveform of a take is drawn on every frame while it plays, so a frame must be cheap.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { WaveformRenderer } from '../src/review/WaveformRenderer.ts';

const WIDTH = 333;
const HEIGHT = 101;
let columns: Array<{ x: number; top: number; bottom: number }> = [];
let resizes = 0;

/** A canvas that counts how often it is resized, and whole pixels only, as in the browser. */
class FakeCanvas {
  clientWidth = WIDTH;
  clientHeight = HEIGHT;
  private readonly size = { width: 300, height: 150 };
  get width(): number { return this.size.width; }
  set width(value: number) { this.size.width = Math.floor(value); resizes += 1; }
  get height(): number { return this.size.height; }
  set height(value: number) { this.size.height = Math.floor(value); }

  getContext(): object {
    let from = { x: 0, y: 0 };
    const nothing = (): void => {};
    return {
      save: nothing, restore: nothing, scale: nothing, clearRect: nothing, beginPath: nothing, stroke: nothing,
      moveTo: (x: number, y: number) => { from = { x, y }; },
      lineTo: (x: number, y: number) => { if (x === from.x) columns.push({ x, top: from.y, bottom: y }); },
    };
  }
}

/** A take that counts how often its samples are read. */
function fakeTrack(samples: number[]): { track: AudioBuffer; reads: () => number } {
  let reads = 0;
  const data = Float32Array.from(samples);
  const track = { length: data.length, getChannelData: () => { reads += 1; return data; } };
  return { track: track as unknown as AudioBuffer, reads: () => reads };
}

const draw = (canvas: FakeCanvas, track: AudioBuffer, ratio: number): boolean =>
  WaveformRenderer.draw(canvas as unknown as HTMLCanvasElement, track, ratio, '#fff');

beforeEach(() => {
  Object.assign(globalThis, { window: { devicePixelRatio: 1.25 } });
  columns = [];
  resizes = 0;
});

test('at a scale of 125 % the canvas is sized once, not on every frame', () => {
  const canvas = new FakeCanvas();
  const { track } = fakeTrack(new Array(1000).fill(0.5));
  for (const ratio of [0, 0.1, 0.2]) draw(canvas, track, ratio);
  assert.equal(resizes, 1);
});

test('the samples of a take are read once per width', () => {
  const canvas = new FakeCanvas();
  const other = new FakeCanvas();
  const [first, second] = [fakeTrack(new Array(1000).fill(0.5)), fakeTrack(new Array(1000).fill(0.1))];
  for (const ratio of [0, 0.1, 0.2]) {
    draw(canvas, first.track, ratio);
    draw(other, second.track, ratio);
  }
  assert.deepEqual([first.reads(), second.reads()], [1, 1]);
  canvas.clientWidth = 200;
  draw(canvas, first.track, 0.3);
  assert.equal(first.reads(), 2);
});

test('each pixel shows the lowest and highest sample behind it, and silence past the end', () => {
  const canvas = new FakeCanvas();
  canvas.clientWidth = 4;
  const middle = HEIGHT * 0.5;
  const reach = HEIGHT * 0.44;
  draw(canvas, fakeTrack([1, -1, 0.5, 0.25, 0, 0, 0, 0]).track, 0);
  assert.equal(columns.length, 5, 'four pixels and the playhead');
  assert.deepEqual(columns[0], { x: 0.5, top: middle - reach, bottom: middle + reach });
  assert.equal(columns[1].top, middle - reach * 0.5);
  columns = [];
  draw(canvas, fakeTrack([1, 1]).track, 0);
  assert.deepEqual(columns[3], { x: 3.5, top: middle, bottom: middle + 1 });
});
