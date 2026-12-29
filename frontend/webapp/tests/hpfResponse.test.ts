// The curve of the high-pass shows the filter that runs: cutoff, slope and Q all change it.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { HpfUiConstants } from '../src/constants/hpfUiConstants.ts';
import { drawHpfCurve } from '../src/workstation/hpfCanvas.ts';
import { hpfGainDb } from '../src/workstation/hpfResponse.ts';

const WIDTH = 360;
const HEIGHT = 140;
const SLOPES = [HpfUiConstants.SLOPE_ORDER_1, HpfUiConstants.SLOPE_ORDER_2, HpfUiConstants.SLOPE_ORDER_3, HpfUiConstants.SLOPE_ORDER_4];

/** The points of the curve that the page draws for these settings. */
function drawn(cutoff: number, slope: string, q: number): number[] {
  const heights: number[] = [];
  const context = {
    fillRect() {}, beginPath() {}, moveTo() {}, stroke() {}, setLineDash() {}, setTransform() {},
    lineTo: (_x: number, y: number) => { heights.push(y); },
  };
  const canvas = { parentElement: { clientWidth: WIDTH, clientHeight: HEIGHT }, getContext: () => context };
  drawHpfCurve(canvas as unknown as HTMLCanvasElement, cutoff, slope, q);
  return heights.slice(0, -1); // the last line is the cutoff mark
}

test('every setting changes the drawn curve', () => {
  const curve = drawn(85, HpfUiConstants.SLOPE_ORDER_3, HpfUiConstants.NEUTRAL_Q);
  assert.equal(curve.length, WIDTH + 1);
  assert.notDeepEqual(drawn(120, HpfUiConstants.SLOPE_ORDER_3, HpfUiConstants.NEUTRAL_Q), curve);
  assert.notDeepEqual(drawn(85, HpfUiConstants.SLOPE_ORDER_2, HpfUiConstants.NEUTRAL_Q), curve);
  assert.notDeepEqual(drawn(85, HpfUiConstants.SLOPE_ORDER_3, 1.5), curve);
});

test('the neutral Q gives 3 dB less at the cutoff, and the strongest resonance stays in the picture', () => {
  for (const slope of SLOPES) {
    assert.ok(Math.abs(hpfGainDb(85, 85, slope, HpfUiConstants.NEUTRAL_Q) + 3.01) < 0.02, slope);
    for (const y of drawn(HpfUiConstants.CUTOFF_SLIDER.max, slope, 2)) assert.ok(y > 0, slope);
  }
});

// node --test cannot load a component, so what redraws the curve is checked in its source.
test('the panel redraws for each setting and for a new size', () => {
  const panel = readFileSync(new URL('../src/components/panels/RaPanelHpf.vue', import.meta.url), 'utf8');
  assert.match(panel, /watch\(\(\) => \[settings\.value\.cutoff, settings\.value\.slope, settings\.value\.qFactor\], redraw\)/);
  assert.match(panel, /new ResizeObserver\(redraw\)/);
});
