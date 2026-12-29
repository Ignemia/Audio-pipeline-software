// The headphones button of the cards, and the model that no preset may change.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { listening, toggleGeneralMonitorNode } = await import('../src/workstation/wsAudition.ts');
const { activeNodes, graphEdges } = await import('../src/workstation/wsState.ts');
const { ALL_CANVAS_NODES } = await import('../src/constants/pipelineDefaults.ts');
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
    listening.generalMonitorCustom = false;
    listening.generalMonitorIds.clear();
    listening.activeAudition = { mode: 'multi', selected_node_ids: [] };
    assert.equal(toggleGeneralMonitorNode(id), true, id);
    assert.deepEqual([...listening.generalMonitorIds], [id]);
  }
});

// node --test cannot load a component, so the wiring of the button is checked in its source.
test('a card has the headphones button and the canvas answers it', () => {
  const card = source('../src/components/RaNodeCard.vue');
  assert.match(card, /class="ra-node-monitor-btn"[\s\S]*?:data-node="meta\.id"[\s\S]*?emit\('toggle-monitor', meta\.id\)/);
  assert.match(source('../src/components/RaPipelineCanvas.vue'), /@toggle-monitor="toggleGeneralMonitorNode"/);
});

// Another denoise model restarts the app, so no preset picks one.
test('no preset of a node or of the pipeline changes the denoise model', () => {
  assert.ok(NODE_PRESETS.denoise);
  for (const preset of Object.values(NODE_PRESETS.denoise)) assert.ok(!('model' in preset.values), preset.label);
  for (const preset of Object.values(OVERARCHING_PRESETS)) {
    assert.ok(!('model' in (preset.values?.denoise ?? {})), preset.label);
  }
});
