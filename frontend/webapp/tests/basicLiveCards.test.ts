// In Basic a live card says in one sentence what happens; the measurements are for Advanced.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import './appHarness.ts';
import { mountComponent, type PageNode } from './mountComponent.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { liveMonitor } = await import('../src/workstation/wsTransport.ts');
const { liveValues } = await import('../src/workstation/telemetryFeed.ts');
const { engineHealth } = await import('../src/workstation/statePoll.ts');
const { readServerState } = await import('../src/workstation/serverState.ts');
const { openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { nodeStates, popup } = await import('../src/workstation/wsState.ts');
const { isCancellingEcho } = await import('../src/workstation/aecDialog.ts');
const load = async (name: string): Promise<object> => (await import(`../src/components/panels/${name}.vue`)).default;
const PANELS = {
  input: await load('RaPanelInput'), output: await load('RaPanelOutput'), aec: await load('RaPanelAec'), gate: await load('RaPanelGate'),
  speech_gate: await load('RaPanelSpeechGate'), limiter: await load('RaPanelLimiter'),
};
type Id = keyof typeof PANELS;

beforeEach(() => Object.assign(connection, { online: true, isOffline: false }));

/** The panel of a node while it measures these values. */
function shown(id: Id, adv: boolean, metrics: Record<string, unknown>): PageNode {
  const latestTelemetry = { input_peak_dbfs: -20, output_peak_dbfs: -20, node_metrics: { [id]: { custom_metrics: metrics } } };
  Object.assign(liveValues, { latestTelemetry, telemetryAtMs: performance.now() });
  openNodePopup(id);
  return mountComponent(PANELS[id], { type: id, nodeState: popup.tempState, adv }).page;
}
const live = (page: PageNode): string => page.findAll('.ra-live-card').map((card) => card.textContent).join(' ');
const GATE = { gate_state: 'OPEN', input_env_dbfs: -20, gain_reduction_db: 0, ambient_floor_dbfs: -60 };
const SPEECH = { vad_state: 'ACTIVE', speech_probability: 0.97, vad_inference_us: 90 };
const ECHO = { loopback_active: true, loopback_dbfs: -30, erle_db: 12 };

test('Basic says what happens', () => {
  assert.match(live(shown('gate', false, GATE)), /Your voice passes/);
  assert.match(live(shown('gate', false, { ...GATE, gate_state: 'CLOSED' })), /held back/);
  assert.match(live(shown('speech_gate', false, SPEECH)), /It hears you speak/);
  assert.match(live(shown('speech_gate', false, { ...SPEECH, vad_state: 'SILENT' })), /It hears no speech/);
  assert.match(live(shown('aec', false, ECHO)), /echo of your speakers is being removed/);
  assert.match(live(shown('aec', false, { loopback_active: false })), /no echo to remove/);
  assert.match(live(shown('input', false, {})), /The level is fine/);
  assert.match(live(shown('output', false, { is_clipping: true })), /Too loud/);
});

test('the echo card says why the sound of the speakers is missing', () => {
  const missing = (adv: boolean, loopback: object): string => {
    engineHealth.speakerCapture = readServerState({ loopback }).speakerCapture;
    return live(shown('aec', adv, { loopback_active: false }));
  };
  const gone = { state: 'lost', reason: 'Speaker removed, changed, or no longer the default' };
  for (const adv of [false, true]) {
    assert.match(missing(adv, gone), /cannot hear your speakers, so their echo stays\. Speaker removed/);
    assert.doesNotMatch(missing(adv, gone), /speakers are quiet/);
    assert.match(missing(adv, { state: 'opening', reason: '' }), /about to listen to your speakers/);
    assert.doesNotMatch(missing(adv, { state: 'running', reason: '' }), /cannot hear|about to listen/);
  }
  assert.match(missing(false, { state: 'running', reason: '' }), /Your speakers are quiet/);
});

test('the echo card says when no echo is cancelled, not that the speakers are quiet', () => {
  const before = { ...nodeStates.aec };
  const said = (settings: object): string => {
    Object.assign(nodeStates.aec, before, settings);
    return live(shown('aec', false, { loopback_active: false }));
  };
  assert.match(said({ cancelSpeakerLoop: false, dereverbEnabled: true }), /^Echo cancelling is off\./);
  assert.match(said({ mode: 'basic', aecStrength: 0 }), /^Echo cancelling is off\./);
  assert.match(said({ mode: 'basic', aecStrength: 1 }), /Your speakers are quiet/);
  assert.equal(isCancellingEcho({ ...before, mode: 'adv', aecStrength: 0 }), true, 'Advanced has its own values');
  Object.assign(nodeStates.aec, before);
});

test('a microphone that gives no level is not called fine', () => {
  for (const levels of [{}, { input_peak_dbfs: -120 }, { input_peak_dbfs: -80 }]) {
    Object.assign(liveValues, { latestTelemetry: { ...levels, node_metrics: {} }, telemetryAtMs: performance.now() });
    openNodePopup('input');
    assert.match(live(mountComponent(PANELS.input, { type: 'input', nodeState: popup.tempState, adv: false }).page), /No sound arrives/);
  }
});

test('Basic shows no measurements for engineers, and Advanced keeps them', () => {
  const words = /dBFS|dBTP|ERLE|Double-Talk|p = |µs|GR:|DC Offset|SHA-256|\/api\//;
  for (const [id, metrics] of [['gate', GATE], ['speech_gate', SPEECH], ['aec', ECHO], ['input', {}], ['output', {}]] as [Id, object][]) {
    assert.doesNotMatch(live(shown(id, false, { ...metrics })), words, id);
    assert.match(live(shown(id, true, { ...metrics })), words, id);
  }
  assert.equal(shown('limiter', false, {}).findAll('#ra-lim-live-in-tp').length, 0);
  assert.equal(shown('limiter', true, {}).findAll('#ra-lim-live-in-tp').length, 1);
  assert.equal(shown('speech_gate', false, SPEECH).findAll('#ra-sgate-hook-clients').length, 0);
  assert.equal(shown('speech_gate', true, SPEECH).findAll('#ra-sgate-hook-clients').length, 1);
});

test('both views warn while the monitor could play into the microphone', () => {
  liveMonitor.monitorEnabled = true;
  for (const adv of [false, true]) assert.equal(shown('aec', adv, ECHO).findAll('#ra-aec-loop-warning').length, 1);
  liveMonitor.monitorEnabled = false;
});

test('the Basic dialog of the microphone shows no expert settings', () => {
  const basic = shown('input', false, {}).textContent;
  assert.doesNotMatch(basic, /DC Offset|Polarity|Signal/);
  assert.match(shown('input', true, {}).textContent, /DC Offset Blocker/);
});

test('the gate cards write negative levels with the minus sign, and dashes without a reading', () => {
  const gate = shown('gate', true, { ...GATE, gain_reduction_db: -3 });
  assert.equal(gate.findAll('#ra-gate-live-db')[0].textContent, '−20.0 dBFS');
  assert.equal(gate.findAll('#ra-gate-live-gr')[0].textContent, 'GR: −3.0 dB');
  assert.equal(gate.findAll('#ra-gate-live-floor-db')[0].textContent, '−60.0 dBFS');
  const speech = shown('speech_gate', true, { ...SPEECH, input_level_dbfs: -42 });
  assert.equal(speech.findAll('#ra-sgate-live-level')[0].textContent, '−42.0 dBFS');
  assert.equal(shown('speech_gate', true, SPEECH).findAll('#ra-sgate-live-level')[0].textContent, '-- dBFS');
});
