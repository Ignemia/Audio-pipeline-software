// The panels of the gates and the echo canceller read their values through settingsOf, never with own defaults.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');
const { settingsOf } = await import('../src/workstation/nodeSettings.ts');

test('a node without stored values has the default settings', () => {
  const defaults = createDefaultNodeStates();
  for (const id of ['aec', 'gate', 'speech_gate'] as const) {
    assert.deepEqual(settingsOf(id, { bypassed: false }), defaults[id]);
  }
});

test('stored values win, also zero, off and empty; unusable ones become the default', () => {
  const stored = { bypassed: true, onThresh: 0, pttReleaseAlign: false, modelPath: '', minLevelDb: null, floorDb: 'low', smoothMs: NaN };
  const settings = settingsOf('speech_gate', stored);
  assert.deepEqual([settings.bypassed, settings.onThresh, settings.pttReleaseAlign, settings.modelPath], [true, 0, false, '']);
  assert.deepEqual([settings.minLevelDb, settings.floorDb, settings.smoothMs], [-50, -120, 20]);
});

test('the panels type no default of their own', () => {
  for (const name of ['PanelAec', 'PanelGate', 'GateLiveCard', 'PanelSpeechGate', 'SpeechGateLiveCard']) {
    const panel = readFileSync(new URL(`../src/components/panels/${name}.vue`, import.meta.url), 'utf8');
    assert.match(panel, /settingsOf\('/, name);
    assert.doesNotMatch(panel, /(numberOr|num)\((props\.)?nodeState|nodeState\.\w+ \?\?/, name);
  }
});
