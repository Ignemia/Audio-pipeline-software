// The dialogs read their values through settingsOf, never with own defaults.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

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

test('the panels type no default of their own', () => {
  const names = [
    'RaPanelInput', 'RaPanelAncInput', 'RaPanelAncFilter', 'RaPanelAec', 'RaPanelGate', 'RaGateLiveCard', 'RaPanelSpeechGate',
    'RaSpeechGateLiveCard', 'RaPanelDenoise', 'RaDenoiseDeviceCard', 'RaPanelHpf', 'RaPanelComp', 'RaPanelLimiter',
  ];
  for (const name of names) {
    const panel = readFileSync(new URL(`../src/components/panels/${name}.vue`, import.meta.url), 'utf8');
    assert.match(panel, /settingsOf\('/, name);
    assert.doesNotMatch(panel, /(numberOr|num|Number|String)\((props\.)?nodeState|nodeState\.\w+ \?\?/, name);
  }
});
