// In a small or low window the name and the value of a setting share one line (finding UI-06), so the Auto Floor
// Guard value is one short word and its margins stand in the help text. They must be the backend's margins.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { PARAM_CLARIFICATIONS } from '../src/constants/clarifications.ts';
import './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');
const { default: RaPanelGate } = await import('../src/components/panels/RaPanelGate.vue' as string);

const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');

test('the Auto Floor Guard help names the margins of the backend', () => {
  const constants = read('../../../src/dsp_nodes/gate/gate_constants/gate_constants.py');
  for (const key of ['FLOOR_OPEN_MARGIN_DB', 'FLOOR_CLOSE_MARGIN_DB']) {
    const margin = new RegExp(`${key}: float = ([\\d.]+)`).exec(constants)?.[1];
    assert.ok(margin && PARAM_CLARIFICATIONS.gate_auto_floor.desc.includes(`${margin} dB`), key);
  }
});

// Three cards share the row: beside its name and help button a value lay on the button.
test('the three sidechain sliders of the gate have their value below', () => {
  const { page } = mountComponent(RaPanelGate, { type: 'gate', nodeState: createDefaultNodeStates().gate, adv: true });
  for (const id of ['ra-val-gate-rms-win', 'ra-val-gate-sc-hpf', 'ra-val-gate-sc-lpf']) {
    assert.ok(page.find(`#${id}`).matches('.ra-param-card__value--below'), id);
  }
});
