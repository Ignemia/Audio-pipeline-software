// Filling the page from the app: a complete saved document, and one with missing and broken values.
import assert from 'node:assert/strict';
import { afterEach, beforeEach, test } from 'node:test';
import { answers, resetPage, samples, settle, writes } from './appHarness.ts';
import { playerCalls } from './fakePlayers.ts';

const { recording } = await import('../src/workstation/abRecording.ts');
const { appFacts, isNodeLocked } = await import('../src/workstation/appFacts.ts');
const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { listening } = await import('../src/workstation/wsAudition.ts');
const { liveMonitor } = await import('../src/workstation/wsTransport.ts');
const state = await import('../src/workstation/wsState.ts');
const { activeNodes, globalState, graphEdges, nodePositions, nodeStates, ui, windowSize } = state;
const { applyHydratedSettings } = await import('../src/workstation/settingsHydration.ts');
const { readSettingsDocument } = await import('../src/workstation/settingsDocument.ts');
const { loadServerDevices } = await import('../src/workstation/wsOutputRouting.ts');
const { loadInitialState } = await import('../src/workstation/statePoll.ts');
const defaults = await import('../src/constants/pipelineDefaults.ts');

const STATE = 'GET /api/state';
const DEVICES = samples['GET /api/devices'].data;
type Json = Record<string, any>;
/** The saved document the real server sends; none of its values is the page's own start value. */
const saved = (): Json => structuredClone(samples[STATE].data.settings) as Json;
const plain = (value: unknown): unknown => JSON.parse(JSON.stringify(value));
const ends = (): string[] => graphEdges.value.map((edge) => `${edge.fromNode} ${edge.toNode} ${edge.toPin}`);
const originalEnvironment = appFacts.environment;

beforeEach(async () => {
  await settle();
  resetPage();
  connection.online = true;
  audioDevices.inputDevices = DEVICES.inputs as typeof audioDevices.inputDevices;
  Object.assign(nodeStates, defaults.createDefaultNodeStates());
  Object.assign(globalState, defaults.createDefaultGlobalState());
  Object.assign(nodePositions, defaults.createDefaultNodePositions());
  graphEdges.value = defaults.createDefaultGraphEdges();
  activeNodes.clear();
  for (const id of defaults.DEFAULT_CHAIN) activeNodes.add(id);
  Object.assign(windowSize, { width: 1200, height: 800 });
});

afterEach(() => {
  appFacts.environment = originalEnvironment;
});

test('a complete document fills every part of the page, and nothing is sent back', async () => {
  answers[STATE] = { data: samples[STATE].data };
  assert.equal(await loadInitialState(), true);
  assert.deepEqual(plain(globalState), {
    appMode: 'adv', activeOverarching: 'far_quiet', gameWarning: false,
    mic: 'Legacy Headset Mic', micSystem: 'Windows WASAPI', phones: 'Desk speakers', buffer: '256',
  });
  assert.equal(nodeStates.input.dev, 'Legacy Headset Mic');
  assert.ok(playerCalls.includes('buffer 256'), 'the monitor player knows the block size');
  const { params } = saved().nodes.gate;
  assert.deepEqual(plain(nodeStates.gate), { ...params, mode: 'adv', bypassed: true, _activePreset: saved().nodes.gate.active_preset });
  assert.equal(nodeStates.eq._activePreset, 'own:warm');
  assert.deepEqual(plain(nodeStates.eq.gains), saved().nodes.eq.params.gains);
  assert.equal('_activePreset' in nodeStates.comp, false);
  assert.deepEqual([...activeNodes], ['input', 'gate', 'hpf', 'anc_input', 'anc_filter', 'output']);
  assert.deepEqual(ends(), [
    'input anc_filter pin-in-main', 'anc_input anc_filter pin-in-anc', 'anc_filter gate pin-in', 'gate hpf pin-in', 'hpf output pin-in',
  ]);
  assert.deepEqual([plain(nodePositions.gate), plain(nodePositions.anc_filter)], [{ x: 111, y: 222 }, { x: 333, y: 44 }]);
  assert.deepEqual(plain(nodePositions.hpf), defaults.createDefaultNodePositions().hpf, 'a card without a saved place stays');
  assert.deepEqual(plain(windowSize), { width: 1000, height: 700 });
  assert.deepEqual(plain(listening.activeAudition), { mode: 'solo', selected_node_ids: ['hpf'] });
  assert.equal(ui.storagePath, 'C:/Users/me/settings.json');
  assert.deepEqual([liveMonitor.monitorEnabled, recording.isRecording, appFacts.settingsSchemaVersion], [true, false, saved().schema_version]);
  await settle();
  assert.deepEqual(writes(), []);
});

test('missing and broken values leave what the page has', async () => {
  const document = saved();
  document.schema_version = 'nine';
  document.global = { app_mode: 'expert', active_overarching: 'moon', game_warning: 'no', buffer_size: 0, monitor_device_name: '' };
  document.nodes = { gate: 'broken', hpf: { params: { cutoff: 120 } }, comp: { mode: 'sideways', params: null } };
  document.graph = { active_nodes: [], edges: 'none', audition: { mode: 'solo' } };
  document.layout = { node_positions: { 'node-gate': { x: 5 }, 'node-hpf': null, 'node-moon': { x: 1, y: 1 } } };
  document.ui = { window_width: 900 };
  audioDevices.inputDevices = audioDevices.inputDevices.map((device) => ({ ...device, host_api: 'ALSA' }));
  appFacts.settingsSchemaVersion = 9;
  const [gate, comp] = [plain(nodeStates.gate), plain(nodeStates.comp)];
  const wires = ends();
  const chain = [...activeNodes];
  assert.equal(applyHydratedSettings(readSettingsDocument(document)), true);
  const { mic, micSystem, ...kept } = plain(globalState) as Json;
  const { mic: _mic, micSystem: _system, ...start } = defaults.createDefaultGlobalState();
  assert.deepEqual(kept, start);
  assert.deepEqual([mic, micSystem], ['Shure MV7', 'ALSA'], 'without a saved name the default microphone is taken');
  assert.deepEqual([plain(nodeStates.gate), plain(nodeStates.comp)], [gate, comp]);
  assert.deepEqual([nodeStates.hpf.cutoff, nodeStates.hpf.mode], [120, 'basic']);
  assert.deepEqual([ends(), [...activeNodes]], [wires, chain]);
  assert.deepEqual(plain(nodePositions), defaults.createDefaultNodePositions());
  assert.deepEqual(plain(windowSize), { width: 1200, height: 800 });
  assert.deepEqual([appFacts.settingsSchemaVersion, connection.isHydrating], [9, false]);
});

test('no document at all changes nothing', () => {
  assert.equal(applyHydratedSettings(readSettingsDocument(null)), false);
  assert.deepEqual(plain(globalState), defaults.createDefaultGlobalState());
});

test('a preset that is no longer in use is forgotten', () => {
  nodeStates.gate._activePreset = 'studio';
  const document = saved();
  document.nodes.gate.active_preset = null;
  applyHydratedSettings(readSettingsDocument(document));
  assert.equal('_activePreset' in nodeStates.gate, false);
});

test('the microphone is found by its name, else by the number the app or the engine names', () => {
  const micFor = (named: Json, engineIndex: number | null = null): string => {
    globalState.mic = '';
    applyHydratedSettings(readSettingsDocument({ global: named }), { engineMicIndex: engineIndex });
    return globalState.mic;
  };
  assert.equal(micFor({ input_device_name: ' legacy headset MIC ', input_device_index: 1 }), 'Legacy Headset Mic');
  assert.equal(micFor({ input_device_index: 4 }, 2), 'Scarlett 2i2 Duplex');
  assert.equal(micFor({}, 2), 'Legacy Headset Mic');
  assert.equal(micFor({}), 'Shure MV7');
});

test('a saved microphone that is not connected stays the chosen one', () => {
  applyHydratedSettings(readSettingsDocument({ global: { input_device_name: ' USB Headset ', input_device_index: 1 } }), { engineMicIndex: 1 });
  assert.deepEqual([globalState.mic, nodeStates.input.dev], ['USB Headset', 'USB Headset']);
  audioDevices.inputDevices = [];
  globalState.mic = '';
  applyHydratedSettings(readSettingsDocument({ global: { input_device_name: 'USB Headset' } }));
  assert.equal(globalState.mic, 'USB Headset', 'also while the list could not be read');
});

test('a window size outside the limits is brought within them', () => {
  applyHydratedSettings(readSettingsDocument({ ui: { window_width: 5000, window_height: 10 } }));
  const { MAX_W, MIN_H } = defaults.WIN_BOUNDS;
  assert.deepEqual(plain(windowSize), { width: MAX_W, height: MIN_H });
});

test('the environment of the app locks nodes', async () => {
  answers[STATE] = { data: { ...samples[STATE].data, environment: { mode: 'implemented_only', locked_nodes: ['anc_filter'] } } };
  await loadInitialState();
  assert.equal(isNodeLocked('anc_filter'), true);
});

test('a refused or lost state changes nothing', async () => {
  for (const answer of [{ isRefused: true }, { isLost: true }]) {
    answers[STATE] = answer;
    assert.equal(await loadInitialState(), false);
    assert.deepEqual(plain(globalState), defaults.createDefaultGlobalState());
  }
});

test('the device lists fill the choices', async () => {
  audioDevices.inputDevices = [];
  globalState.mic = 'Legacy Headset Mic';
  answers['GET /api/devices'] = { data: DEVICES };
  assert.equal(await loadServerDevices(), true);
  assert.equal(globalState.mic, 'Legacy Headset Mic', 'a list chooses no microphone');
  assert.deepEqual(audioDevices.inputDevices.map((device) => device.name), ['Shure MV7', 'Legacy Headset Mic', 'Scarlett 2i2 Duplex']);
  assert.deepEqual(audioDevices.playbackOutputs.map((device) => device.name), ['Mock Desk Speakers', 'Mock Studio Interface']);
});
