// Every value an ANC preset saves must be one the dialogs can show.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { ANC_FILTER_BANDS, ANC_REFERENCE_MICS } = await import('../src/constants/ancChoices.ts');
const { NODE_PRESETS } = await import('../src/constants/nodePresets.ts');

test('the reference microphone of every preset is in the list', () => {
  const listed = ANC_REFERENCE_MICS.map((mic) => mic.value);
  for (const preset of Object.values(NODE_PRESETS.anc_input ?? {})) assert.ok(listed.includes(String(preset.values.dev)), preset.label);
});

test('the frequency range of every preset is in the list', () => {
  const listed = ANC_FILTER_BANDS.map((band) => band.value);
  for (const preset of Object.values(NODE_PRESETS.anc_filter ?? {})) assert.ok(listed.includes(String(preset.values.filterBand)), preset.label);
});
