// On a screen scaled to 150 % the plots have as many pixels as the screen shows, and keep their coordinates.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { drawEqCanvas } = await import('../src/workstation/eqCanvas.ts');
const { drawHpfCurve } = await import('../src/workstation/hpfCanvas.ts');

/** A canvas in a box of 360 by 140 that notes how its drawing is scaled. */
function fakeCanvas(): { element: HTMLCanvasElement; scales: number[][] } {
  const scales: number[][] = [];
  const context = new Proxy({}, {
    get: (_target, name) => (name === 'setTransform' ? (...matrix: number[]) => void scales.push(matrix)
      : name === 'measureText' ? () => ({ width: 0 }) : () => {}),
    set: () => true,
  });
  const element = { width: 0, height: 0, parentElement: { clientWidth: 360, clientHeight: 140 }, getContext: () => context };
  return { element: element as unknown as HTMLCanvasElement, scales };
}

test('both filter plots are drawn with one pixel per screen pixel', (context) => {
  Object.assign(globalThis, { devicePixelRatio: 1.5 });
  context.after(() => Object.assign(globalThis, { devicePixelRatio: 1 }));
  const eq = fakeCanvas();
  const drawn = drawEqCanvas(eq.element, {
    gains: [0], frequencies: [1000], slopes: [0], slopeManual: [0], response: null, showHandles: false, hovered: -1, dragged: -1,
  });
  const hpf = fakeCanvas();
  drawHpfCurve(hpf.element, 85, '18 dB/oct', 0.707);
  for (const { element, scales } of [eq, hpf]) {
    assert.deepEqual([element.width, element.height], [540, 210]);
    assert.deepEqual(scales, [[1.5, 0, 0, 1.5, 0, 0]]);
  }
  assert.equal(drawn?.points[0].y, 70, 'the points stay in the pixels of the page, for the pointer');
});
