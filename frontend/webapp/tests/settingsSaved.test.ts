// What OK of the Settings page saves: the whole document after a preset, the global values without one.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import type { AuditionState } from '../src/types/pipeline.ts';
import { answers, resetPage, samples, sentTo, settle, writes } from './appHarness.ts';

const { appFacts } = await import('../src/workstation/appFacts.ts');
const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { activeNodes, globalState, graphEdges, nodePositions, nodeStates, windowSize } = await import('../src/workstation/wsState.ts');
const { discardSettings, enterSettings, saveSettings } = await import('../src/workstation/settingsSession.ts');
const { onSelectGlobalMic, onSelectGlobalOverarching, selectGlobalMode, setSettingsDraftBuffer } = await import('../src/workstation/settingsEdit.ts');
const { syncAuditionStateFromServer } = await import('../src/workstation/wsAudition.ts');
const { OVERARCHING_PRESETS } = await import('../src/constants/overarchingPresets.ts');
const defaults = await import('../src/constants/pipelineDefaults.ts');

type Json = Record<string, any>;
const FREQS = [100, 1000, 8000];
const GAINS: Record<string, number[]> = { balanced: [1, 0, 2], clarity: [-2, 1, 4], radio: [3, -1, 2] };
const LIBRARY = {
  frequencies: FREQS,
  presets: Object.entries(GAINS).map(([id, general]) => ({ id, title: id, note: '', hidden: false, curves: { general } })),
  own: [],
};
const PRESETS = Object.entries(OVERARCHING_PRESETS).filter(([, preset]) => preset.values !== null);

/** Press OK on a page where `choose` changed something; the documents saved at once. */
async function saveWith(choose: () => void): Promise<Json[]> {
  enterSettings();
  choose();
  saveSettings();
  await settle();
  return sentTo('PUT /api/settings').map((body) => body.settings as Json);
}

/** Puts everything the page saves back to its start values. */
function startValues(): void {
  Object.assign(nodeStates, defaults.createDefaultNodeStates());
  Object.assign(globalState, defaults.createDefaultGlobalState(), { mic: 'Shure MV7' });
  Object.assign(nodePositions, defaults.createDefaultNodePositions());
  graphEdges.value = defaults.createDefaultGraphEdges();
  activeNodes.clear();
  for (const id of defaults.DEFAULT_CHAIN) activeNodes.add(id);
}

beforeEach(async () => {
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  appFacts.settingsSchemaVersion = 9;
  audioDevices.inputDevices = samples['GET /api/devices'].data.inputs as typeof audioDevices.inputDevices;
  for (const key of ['GET /api/devices', 'GET /api/output-routing']) answers[key] = { data: samples[key].data };
  answers['GET /api/eq/presets'] = { data: LIBRARY };
  startValues();
});

test('a preset saves one complete document', async () => {
  nodePositions.gate = { x: 111, y: 222 };
  Object.assign(windowSize, { width: 1001, height: 702 });
  nodeStates.hpf.bypassed = true;
  const [document, ...others] = await saveWith(() => {
    onSelectGlobalOverarching('far_noisy');
    onSelectGlobalMic('Legacy Headset Mic');
  });
  assert.deepEqual(others, []);
  assert.equal(sentTo('PUT /api/global').length, 0, 'the document already carries the global values');
  assert.equal(document.schema_version, 9);
  assert.deepEqual(document.global, {
    app_mode: globalState.appMode, active_overarching: 'far_noisy', hardware_tier: globalState.hardwareTier,
    game_warning: globalState.gameWarning, input_device_name: 'Legacy Headset Mic', input_device_index: 2,
    monitor_device_name: '', buffer_size: 480,
  });
  assert.deepEqual(Object.keys(document.nodes).sort(), Object.keys(nodeStates).sort());
  assert.deepEqual([document.nodes.hpf.bypassed, document.nodes.hpf.enabled], [true, false]);
  assert.deepEqual([document.nodes.gate.bypassed, document.nodes.gate.enabled], [false, true]);
  assert.deepEqual(document.graph.active_nodes, defaults.DEFAULT_CHAIN);
  assert.deepEqual(
    document.graph.edges.map((edge: Json) => [edge.source_id, edge.target_id, edge.target_port]),
    defaults.createDefaultGraphEdges().map((edge) => [edge.fromNode, edge.toNode, 'main']),
  );
  assert.deepEqual(document.layout.node_positions['node-gate'], { x: 111, y: 222 });
  assert.deepEqual(document.ui, { window_width: 1001, window_height: 702 });
});

test('a preset saves what is heard now, so that the app does not switch it', async () => {
  const auditions: AuditionState[] = [{ mode: 'multi', selected_node_ids: ['input', 'gate'] }, { mode: 'output', selected_node_ids: ['output'] }];
  for (const heard of auditions) {
    syncAuditionStateFromServer(heard);
    resetPage();
    const [document] = await saveWith(() => onSelectGlobalOverarching('far_quiet'));
    assert.deepEqual(document.graph.audition, heard);
    assert.deepEqual(sentTo('POST /api/audition'), []);
  }
});

test('the page keeps its own marks out of the values of a node', async () => {
  nodeStates.gate._activePreset = 'close_noisy';
  const [document] = await saveWith(() => onSelectGlobalOverarching('close_balanced'));
  for (const [id, node] of Object.entries(document.nodes as Json)) {
    for (const mark of ['mode', 'bypassed', '_activePreset']) assert.equal(mark in node.params, false, `${mark} of ${id}`);
  }
  assert.equal(document.nodes.gate.active_preset, null, 'the values are no longer those of the gate preset');
});

test('every preset saves its own values, whatever was set before', async () => {
  assert.equal(PRESETS.length, 6);
  for (const [id, { values, eqPreset }] of PRESETS) {
    const results: Json[] = [];
    for (const earlier of [null, 'far_quiet', 'close_construction']) {
      startValues();
      if (earlier) await saveWith(() => onSelectGlobalOverarching(earlier));
      Object.assign(nodeStates.comp, earlier ? { ratio: 9.5, yellTame: 99 } : {});
      resetPage();
      answers['GET /api/eq/presets'] = { data: LIBRARY };
      const [document] = await saveWith(() => onSelectGlobalOverarching(id));
      results.push(document);
    }
    for (const [nodeId, nodeValues] of Object.entries(values as Json)) {
      for (const [name, value] of Object.entries(nodeValues)) {
        assert.equal(results[0].nodes[nodeId].params[name], value, `${id}: ${name} of ${nodeId}`);
      }
    }
    assert.deepEqual(results[0].nodes.eq.params.gains, GAINS[eqPreset as string], `${id}: equalizer`);
    assert.equal(results[0].global.active_overarching, id);
    assert.deepEqual(results[1].nodes, results[0].nodes, `${id} after far_quiet`);
    assert.deepEqual(results[2].nodes, results[0].nodes, `${id} after close_construction`);
  }
});

test('a preset whose equalizer curve cannot be read keeps the old curve and its name', async () => {
  answers['GET /api/eq/presets'] = { isRefused: true };
  const { gains, _activePreset: name } = JSON.parse(JSON.stringify(nodeStates.eq));
  const [document] = await saveWith(() => onSelectGlobalOverarching('far_quiet'));
  assert.deepEqual(document.nodes.eq.params.gains, gains);
  assert.equal(document.nodes.eq.active_preset, name ?? null);
  assert.equal(document.nodes.comp.params.ratio, 4.5, 'the other filters still take the preset');
});

test('without a new preset only the global values are saved', async () => {
  const documents = await saveWith(() => {
    selectGlobalMode('adv');
    onSelectGlobalMic('Legacy Headset Mic');
  });
  assert.deepEqual(documents, []);
  assert.deepEqual(writes(), [{
    method: 'PUT',
    path: '/api/global',
    body: {
      app_mode: 'adv', active_overarching: globalState.activeOverarching, hardware_tier: globalState.hardwareTier,
      mic: 'Legacy Headset Mic', input_device_index: 2, phones: '', buffer: 480,
    },
  }]);
});

test('a level of detail that was not changed leaves every node on its own, and is not sent', async () => {
  nodeStates.gate.mode = 'adv';
  await saveWith(() => setSettingsDraftBuffer('256'));
  const [sent] = sentTo('PUT /api/global');
  assert.equal(sent.buffer, 256);
  assert.equal('app_mode' in sent, false, 'the app would give it to every node');
  assert.deepEqual([nodeStates.gate.mode, nodeStates.comp.mode], ['adv', 'basic']);
  const [document] = await saveWith(() => onSelectGlobalOverarching('far_quiet'));
  assert.deepEqual([document.nodes.gate.mode, document.nodes.comp.mode, document.global.app_mode], ['adv', 'basic', 'basic']);
});

test('a changed level of detail goes to every node', async () => {
  nodeStates.gate.mode = 'adv';
  const [document] = await saveWith(() => {
    selectGlobalMode('adv');
    onSelectGlobalOverarching('far_quiet');
  });
  assert.equal(document.global.app_mode, 'adv');
  assert.deepEqual(new Set(Object.values(document.nodes as Json).map((node) => node.mode)), new Set(['adv']));
  await saveWith(() => selectGlobalMode('basic'));
  assert.equal(sentTo('PUT /api/global').at(-1)?.app_mode, 'basic');
  assert.deepEqual(new Set(Object.values(nodeStates).map((node) => node.mode)), new Set(['basic']));
});
