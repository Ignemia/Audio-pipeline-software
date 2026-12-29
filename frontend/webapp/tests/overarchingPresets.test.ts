// A preset of the whole pipeline gives the same settings whatever was chosen before it.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');
const { OVERARCHING_PRESETS } = await import('../src/constants/overarchingPresets.ts');
const { applyOverarchingValues } = await import('../src/workstation/settingsEdit.ts');

const presets = Object.values(OVERARCHING_PRESETS).flatMap(({ values }) => (values ? [values] : []));

test('the result of a preset does not depend on the preset before it', () => {
  assert.equal(presets.length, 6);
  for (const values of presets) {
    const direct = createDefaultNodeStates();
    applyOverarchingValues(direct, values);
    for (const earlier of presets) {
      const states = createDefaultNodeStates();
      applyOverarchingValues(states, earlier);
      applyOverarchingValues(states, values);
      assert.deepEqual(states, direct);
    }
  }
});

test('a preset replaces the gate times and the knee set by hand and keeps what it does not name', () => {
  const states = createDefaultNodeStates();
  Object.assign(states.gate, { hold: 400, release: 900, sidechainEnabled: false, attack: 7 });
  Object.assign(states.comp, { knee: 20 });
  applyOverarchingValues(states, OVERARCHING_PRESETS.close_noisy.values);
  const { hold, release, sidechainEnabled, attack } = states.gate;
  assert.deepEqual({ hold, release, sidechainEnabled, attack }, { hold: 150, release: 200, sidechainEnabled: true, attack: 7 });
  assert.equal(states.comp.knee, 6);
});

test('the ceiling and the whisper boost of every preset are the researched ones', () => {
  // docs/dsp_research/compressor_and_limiter.md, section 7.5: [ceiling, upward boost] in dB.
  const researched = {
    close_balanced: [-1.0, 4.0], close_noisy: [-1.0, 2.0], close_construction: [-1.5, 0.0],
    far_quiet: [-1.0, 5.5], far_noisy: [-1.5, 1.5], broadcast_pro: [-1.0, 4.0],
  };
  const used = Object.entries(OVERARCHING_PRESETS).flatMap(([id, { values }]) =>
    values ? [[id, [values.limiter.ceiling, values.comp.whisperBoost]]] : []);
  assert.deepEqual(Object.fromEntries(used), researched);
});
