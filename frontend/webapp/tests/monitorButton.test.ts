// The headphones button of the cards, and the model that no preset may change.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextTick } from 'vue';
import './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { default: RaPipelineCanvas } = await import('../src/components/RaPipelineCanvas.vue');
const { listening, toggleGeneralMonitorNode } = await import('../src/workstation/wsAudition.ts');
const { activeNodes, graphEdges, popup } = await import('../src/workstation/wsState.ts');
const { ALL_CANVAS_NODES } = await import('../src/constants/pipelineDefaults.ts');
const { NODE_PRESETS } = await import('../src/constants/nodePresets.ts');
const { OVERARCHING_PRESETS } = await import('../src/constants/overarchingPresets.ts');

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

test('a press on the headphones button of a card is answered and shown, and opens nothing', async () => {
  graphEdges.value = [];
  activeNodes.add('gate');
  Object.assign(listening, { generalMonitorCustom: false, activeAudition: { mode: 'multi', selected_node_ids: [] } });
  listening.generalMonitorIds.clear();
  const { page, unmount } = mountComponent(RaPipelineCanvas);
  const button = page.find('[data-node-id="gate"]').find('.ra-monitor-btn');
  assert.equal(button.attr('aria-pressed'), 'false');
  button.fire('click');
  await nextTick();
  assert.deepEqual([...listening.generalMonitorIds], ['gate']);
  assert.equal(button.attr('aria-pressed'), 'true');
  assert.equal(popup.nodeType, null);
  unmount();
});

// Another denoise model restarts the app, so no preset picks one.
test('no preset of a node or of the pipeline changes the denoise model', () => {
  assert.ok(NODE_PRESETS.denoise);
  for (const preset of Object.values(NODE_PRESETS.denoise)) assert.ok(!('model' in preset.values), preset.label);
  for (const preset of Object.values(OVERARCHING_PRESETS)) {
    assert.ok(!('model' in (preset.values?.denoise ?? {})), preset.label);
  }
});
