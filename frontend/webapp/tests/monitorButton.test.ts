// The headphones button of the cards, and the model that no preset may change.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { toggleGeneralMonitorNode } = await import('../src/workstation/wsAudition.ts');
const { activeNodes, bridge, graphEdges } = await import('../src/workstation/wsState.ts');
const { ALL_CANVAS_NODES, createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');
const { NODE_PRESETS } = await import('../src/constants/nodePresets.ts');
const { OVERARCHING_PRESETS } = await import('../src/constants/overarchingPresets.ts');

const source = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');

test('the headphones button of every canvas node adds that node to what is heard', () => {
  assert.deepEqual(
    [...ALL_CANVAS_NODES].sort(),
    ['aec', 'anc_filter', 'anc_input', 'comp', 'denoise', 'eq', 'gate', 'hpf', 'input', 'limiter', 'output', 'speech_gate'],
  );
  graphEdges.value = [];
  for (const id of ALL_CANVAS_NODES) activeNodes.add(id);
  for (const id of ALL_CANVAS_NODES) {
    bridge.generalMonitorCustom = false;
    bridge.generalMonitorIds.clear();
    bridge.activeAudition = { mode: 'multi', selected_node_ids: [] };
    assert.equal(toggleGeneralMonitorNode(id), true, id);
    assert.deepEqual([...bridge.generalMonitorIds], [id]);
  }
});

// node --test cannot load a component, so the wiring of the button is checked in its source.
test('a card has the headphones button and the canvas answers it', () => {
  const card = source('../src/components/NodeCard.vue');
  assert.match(card, /class="ra-node-monitor-btn"[\s\S]*?:data-node="meta\.id"[\s\S]*?emit\('toggle-monitor', meta\.id\)/);
  assert.match(source('../src/components/PipelineCanvas.vue'), /@toggle-monitor="toggleGeneralMonitorNode"/);
});

// Another denoise model restarts the app, so no preset picks one.
test('no preset of a node or of the pipeline changes the denoise model', () => {
  for (const preset of Object.values(NODE_PRESETS.denoise)) assert.ok(!('model' in preset.values), preset.label);
  for (const preset of Object.values(OVERARCHING_PRESETS)) {
    const states = createDefaultNodeStates();
    const before = states.denoise.model;
    preset.apply?.(states);
    assert.equal(states.denoise.model, before, preset.label);
  }
});
