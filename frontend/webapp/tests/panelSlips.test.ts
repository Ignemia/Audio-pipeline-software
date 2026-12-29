// Small slips of the dialogs that were seen before and must not come back.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';
import { openPanel } from './nodePanels.ts';
import { sizeCanvas } from './pageCanvas.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');
const { dbToY, xOfHz } = await import('../src/workstation/eqView.ts');
const { levelPercent } = await import('../src/workstation/liveTelemetry.ts');

test('only the main mouse button grabs something on the equalizer canvas', async () => {
  const { page, nodeState } = await openPanel('eq', false);
  const { canvas } = await sizeCanvas(page.find('#ra-eq-canvas'), 600, 240);
  const gains = nodeState.gains as number[];
  const onFirstBand = { clientX: xOfHz((nodeState.frequencies as number[])[0], 600), clientY: dbToY(0, 240) };
  for (const button of [2, 1, 0]) {
    canvas.fire('pointerdown', { ...onFirstBand, button });
    canvas.fire('pointermove', { ...onFirstBand, clientY: dbToY(6, 240) });
    canvas.fire('pointerup', onFirstBand);
    assert.equal(gains[0], button === 0 ? 6 : 0, `button ${button}`);
  }
});

test('the manual delay slider without a stored delay shows the default delay', async () => {
  const { page } = await openPanel('aec', true, { manualDelayMs: undefined });
  const delay = createDefaultNodeStates().aec.manualDelayMs;
  assert.equal(page.find('[aria-label="Manual Delay Offset"]').attr('value'), String(delay));
  assert.equal(page.find('#ra-val-aec-manual-delay').textContent, `${delay} ms`);
});

test('the gate card draws the stored close threshold in both modes', async () => {
  for (const adv of [false, true]) {
    const { page } = await openPanel('gate', adv, { thresh: -40, closeThresh: -52 });
    assert.deepEqual(page.find('#ra-gate-live-close-marker').attrs.style, { left: `${levelPercent(-52).toFixed(1)}%` });
  }
});

test('the close threshold of the gate cannot be set above the open one', async () => {
  const { page } = await openPanel('gate', true, { thresh: -40, closeThresh: -30 });
  const slider = page.find('#ra-slider-gate-close-thresh');
  assert.equal(slider.attr('max'), '-40');
  assert.equal(slider.attr('value'), '-40');
  assert.equal(page.find('#ra-val-close-thresh').textContent, '-40.0 dB');
});

test('the help of an echo canceller setting has the name of the setting', async () => {
  for (const adv of [false, true]) {
    const names = (await openPanel('aec', adv)).page.findAll('.ra-param-card__name').filter((name) => name.findAll('.ra-help-btn').length > 0);
    assert.ok(names.length >= 5);
    for (const name of names) {
      assert.equal(name.find('.ra-help-btn').attr('aria-label'), `Help: ${name.find('span').textContent}`);
    }
  }
});

test('the double-talk slider shows its default as it is and can be set back to it', async () => {
  const { page, nodeState } = await openPanel('aec', true);
  const slider = page.find('[aria-label="Double-Talk Sensitivity"]');
  const steps = (Number(nodeState.dtdSensitivity) - Number(slider.attr('min'))) / Number(slider.attr('step'));
  assert.ok(Math.abs(steps - Math.round(steps)) < 1e-9, `${steps} steps`);
  assert.equal(page.find('#ra-val-aec-dtd').textContent, String(nodeState.dtdSensitivity));
});
