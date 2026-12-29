// Every value an ANC preset saves must be one the dialogs can show.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { ANC_FILTER_BANDS, ANC_FILTER_ORDERS, ANC_REFERENCE_MICS, ancChoiceCode } = await import('../src/constants/ancChoices.ts');
const { NODE_PRESETS } = await import('../src/constants/nodePresets.ts');
const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');

test('the reference microphone of every preset is in the list', () => {
  const listed = ANC_REFERENCE_MICS.map((mic) => mic.value);
  for (const preset of Object.values(NODE_PRESETS.anc_input ?? {})) assert.ok(listed.includes(String(preset.values.dev)), preset.label);
});

test('the frequency range of every preset is in the list', () => {
  const listed = ANC_FILTER_BANDS.map((band) => band.value);
  for (const preset of Object.values(NODE_PRESETS.anc_filter ?? {})) assert.ok(listed.includes(String(preset.values.filterBand)), preset.label);
});

test('a code and the display text of an earlier version both name the choice', () => {
  assert.equal(ancChoiceCode(ANC_REFERENCE_MICS, 'webcam'), 'webcam');
  assert.equal(ancChoiceCode(ANC_REFERENCE_MICS, 'HD Webcam Mic (Room Sensor)'), 'webcam');
  assert.equal(ancChoiceCode(ANC_FILTER_BANDS, 'Low-Mid (Fans/AC: 40 Hz - 2 kHz)'), 'low_mid');
  assert.equal(ancChoiceCode(ANC_FILTER_ORDERS, '256 Taps'), '256');
  assert.equal(ancChoiceCode(ANC_REFERENCE_MICS, ''), '');
});

test('the ranges and filter lengths the app starts with are saved codes', () => {
  const start = createDefaultNodeStates().anc_filter;
  assert.ok(ANC_FILTER_BANDS.some((band) => band.value === start.filterBand));
  assert.ok(ANC_FILTER_ORDERS.some((order) => order.value === start.filterOrder));
});
