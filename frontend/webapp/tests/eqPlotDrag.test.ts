// The equalizer plot: what a drag changes with the locks and Shift, what is sent, and the line of the app.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { answers, holdNext, holdPageTimers, resetPage, sentTo, settle } from './appHarness.ts';
import { openPanel, type OpenPanel } from './nodePanels.ts';
import { sizeCanvas, type PageCanvas } from './pageCanvas.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { cancelNodePreview } = await import('../src/workstation/nodeParamQueue.ts');
const { refreshEqResponse } = await import('../src/workstation/eqResponseStore.ts');
const { PLOT_NOTICE } = await import('../src/workstation/eqPlotNotice.ts');
const { EQ_THEME } = await import('../src/constants/eqTheme.ts');
const { EqCurveTypes } = await import('../src/constants/eqCurveTypes.ts');
const { dbToY, handleEnd, xOfHz } = await import('../src/workstation/eqView.ts');

const WIDTH = 600;
const HEIGHT = 240;
const BAND = 2;
const NODE = '/api/nodes/eq';

interface OpenPlot extends OpenPanel {
  plot: PageCanvas;
  gains: number[];
  frequencies: number[];
}

/** The equalizer dialog with its plot drawn. */
async function openPlot(adv: boolean, changes: Record<string, unknown> = {}): Promise<OpenPlot> {
  const panel = await openPanel('eq', adv, changes);
  const plot = await sizeCanvas(panel.page.find('#ra-eq-canvas'), WIDTH, HEIGHT);
  return { ...panel, plot, gains: panel.nodeState.gains as number[], frequencies: panel.nodeState.frequencies as number[] };
}

/** Where a frequency and a gain are on the plot. */
const at = (hz: number, db: number): { clientX: number; clientY: number } => ({ clientX: xOfHz(hz, WIDTH), clientY: dbToY(db, HEIGHT) });

/** Press at one place, move to another and let go there. */
function drag({ plot }: OpenPlot, from: object, to: object, keys: object = {}): void {
  plot.canvas.fire('pointerdown', { ...from, pointerId: 1 });
  plot.canvas.fire('pointermove', { ...to, ...keys });
  plot.canvas.fire('pointerup', { ...to, ...keys });
}

/** The line the app worked out, as the plot shows it. */
const targetLine = ({ plot }: OpenPlot): [number, number][] | undefined => plot.lines.find(({ color }) => color === EQ_THEME.accent)?.points;
const answerWith = (db: number): Record<string, unknown> => ({
  response: { freqs_hz: [100, 1000], target_db: [db, db], response_db: [0, 0], removed: [] },
});

beforeEach(async () => {
  cancelNodePreview();
  await settle();
  resetPage();
  connection.online = true;
});

for (const [name, adv, locks, keys, moves] of [
  ['Basic moves the gain, the frequency is fixed', false, { lockHorizontal: false }, {}, [true, false]],
  ['Advanced moves both', true, { lockHorizontal: false }, {}, [true, true]],
  ['"Lock frequency" keeps the frequency', true, { lockHorizontal: true }, {}, [true, false]],
  ['"Lock gain" keeps the gain', true, { lockHorizontal: false, lockVertical: true }, {}, [false, true]],
  ['both locks keep both', true, { lockHorizontal: true, lockVertical: true }, {}, [false, false]],
  ['Shift keeps the frequency', true, { lockHorizontal: false }, { shiftKey: true }, [true, false]],
] as const) {
  test(`a drag of a point: ${name}`, async () => {
    const open = await openPlot(adv, locks);
    const start = open.frequencies[BAND];
    const others = open.gains.filter((_gain, index) => index !== BAND);
    const target = Math.round(start * 1.2);
    drag(open, at(start, 0), at(target, 6), keys);
    assert.deepEqual([open.gains[BAND], open.frequencies[BAND]], [moves[0] ? 6 : 0, moves[1] ? target : start]);
    assert.deepEqual(open.gains.filter((_gain, index) => index !== BAND), others);
    open.unmount();
  });
}

test('a handle turns the curve at its point, and the point beside it still moves', async () => {
  const open = await openPlot(true, { curveType: EqCurveTypes.HANDLES, lockHorizontal: false });
  const hz = open.frequencies[BAND];
  const end = handleEnd(open.frequencies, BAND, 0, 0, 1, HEIGHT);
  drag(open, at(end.hz, end.db), at(end.hz, 3));
  const slopes = open.nodeState.slopes as number[];
  assert.ok(Math.abs(slopes[BAND] - 3 / Math.log2(end.hz / hz)) < 0.01, String(slopes[BAND]));
  assert.deepEqual((open.nodeState.slopeManual as number[]).map(Boolean), open.gains.map((_gain, index) => index === BAND));
  assert.deepEqual([open.gains[BAND], open.frequencies[BAND]], [0, hz]);
  await nextTick();
  drag(open, at(hz, 0), at(hz, -6));
  assert.equal(open.gains[BAND], -6);
  open.unmount();
});

test('letting go sends the last place at once', async () => {
  holdPageTimers(); // what waits for its timer is never sent here
  const open = await openPlot(false);
  const hz = open.frequencies[BAND];
  open.plot.canvas.fire('pointerdown', at(hz, 0));
  for (const db of [1, 2, 3]) open.plot.canvas.fire('pointermove', at(hz, db));
  await settle();
  const sentGains = (): number[] => sentTo(`PUT ${NODE}`).map(({ params }) => (params as { gains: number[] }).gains[BAND]);
  assert.ok(!sentGains().includes(3), 'while it is dragged only some places are sent');
  open.plot.canvas.fire('pointerup', at(hz, 3));
  await settle();
  assert.equal(sentGains().at(-1), 3);
  assert.equal(sentTo(`PUT ${NODE}`).at(-1)?.preview, true);
  open.plot.canvas.fire('pointermove', at(hz, 9));
  assert.equal(open.gains[BAND], 3, 'nothing is held any more');
  open.unmount();
});

test('the late line of an earlier opening is not shown', async () => {
  const open = await openPlot(false);
  const answerFirst = holdNext(`GET ${NODE}`);
  const answerSecond = holdNext(`GET ${NODE}`);
  const first = refreshEqResponse();
  const second = refreshEqResponse();
  answerFirst({ data: answerWith(-6) });
  await first;
  await nextTick();
  assert.equal(targetLine(open), undefined, 'the newer one is still awaited');
  answerSecond({ data: answerWith(6) });
  await second;
  await nextTick();
  assert.deepEqual(targetLine(open)?.map(([, y]) => y), [dbToY(6, HEIGHT), dbToY(6, HEIGHT)]);
  open.unmount();
});

test('without an answer the plot says so and keeps its points, until a change brings the line', async () => {
  const open = await openPlot(false);
  answers[`GET ${NODE}`] = { isRefused: true };
  await refreshEqResponse();
  await nextTick();
  assert.equal(open.page.find('.ra-plot__notice').textContent, PLOT_NOTICE.curveFailed);
  assert.equal(targetLine(open), undefined);
  answers[`PUT ${NODE}`] = { data: answerWith(3) };
  drag(open, at(open.frequencies[BAND], 0), at(open.frequencies[BAND], 3));
  await settle();
  assert.equal(targetLine(open)?.[0][1], dbToY(3, HEIGHT));
  assert.notEqual(open.page.findAll('.ra-plot__notice')[0]?.textContent, PLOT_NOTICE.curveFailed);
  open.unmount();
});
