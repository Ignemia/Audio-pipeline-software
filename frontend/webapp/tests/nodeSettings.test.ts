// The dialogs read their values through settingsOf, never with own defaults.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { settle } from './appHarness.ts';
import { openPanel, openPanels, PANELS } from './nodePanels.ts';
import type { NodeId } from '../src/types/pipeline.ts';

const { ALL_CANVAS_NODES, createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');
const { settingsOf } = await import('../src/workstation/nodeSettings.ts');

test('a node without stored values has the default settings', () => {
  const defaults = createDefaultNodeStates();
  for (const id of ALL_CANVAS_NODES) assert.deepEqual(settingsOf(id, { bypassed: false }), defaults[id]);
});

test('stored values win, also zero, off and empty; unusable ones become the default', () => {
  const stored = { bypassed: true, onThresh: 0, pttReleaseAlign: false, failPolicy: '', minLevelDb: null, floorDb: 'low', smoothMs: NaN };
  const settings = settingsOf('speech_gate', stored);
  assert.deepEqual([settings.bypassed, settings.onThresh, settings.pttReleaseAlign, settings.failPolicy], [true, 0, false, '']);
  assert.deepEqual([settings.minLevelDb, settings.floorDb, settings.smoothMs], [-50, -120, 20]);
});

/** How the dialog is opened, and the yell clamp, which is worked out from the ratio when it is missing. */
const KEPT = new Set(['mode', 'bypassed', 'yellTame']);

/** What a panel shows with these settings, control by control. */
async function shown(type: NodeId, adv: boolean, changes: Record<string, unknown>): Promise<unknown[]> {
  const { page } = await openPanel(type, adv, changes);
  const controls = page.querySelectorAll('input, option, button, .ra-param-card__value');
  return controls.map((item) => ['value', 'selected', 'checked', 'aria-pressed', 'aria-valuetext', 'min', 'max'].map((name) => item.attr(name)).concat(item.textContent));
}

test('a panel shows a missing setting as the default of the node, never as one of its own', async () => {
  const defaults = createDefaultNodeStates();
  await openPanels(); // reads the state of the models once, so that it does not change between two pictures
  await settle();
  for (const type of Object.keys(PANELS) as NodeId[]) {
    if (type === 'eq') continue; // its lists of bands belong together and are never left out
    const missing = Object.fromEntries(Object.keys(defaults[type]).filter((key) => !KEPT.has(key)).map((key) => [key, undefined]));
    for (const adv of [false, true]) assert.deepEqual(await shown(type, adv, missing), await shown(type, adv, {}), `${type} ${adv ? 'adv' : 'basic'}`);
  }
});
