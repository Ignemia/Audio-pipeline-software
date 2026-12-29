// The texts of the graph cards and of the health pill in the title bar: a value goes in, a text comes out.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import './appHarness.ts';
import type { NodeBaseState, NodeId } from '../src/types/pipeline';

const { applyTelemetryToCard, buildCardView } = await import('../src/workstation/nodeCardStats.ts');
const { healthPillView, nodeFaultBadgeText, nodeFaultState, nodeFaultTooltip, summarizeDspHealth } = await import('../src/workstation/dspHealthSummary.ts');
const { denoiseStore } = await import('../src/workstation/denoiseStore.ts');
const { createDefaultNodeStates, NODE_CATALOG_META } = await import('../src/constants/pipelineDefaults.ts');
const { outputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { connection } = await import('../src/workstation/connection.ts');
beforeEach(() => { connection.isOffline = false; });

const state = (values: Record<string, unknown>): NodeBaseState => values as unknown as NodeBaseState;

/** The card of a node with these settings, as badge and row values, after the telemetry if there is any. */
function card(type: NodeId, values: Record<string, unknown>, telemetry: Record<string, unknown> | null = null) {
  const view = applyTelemetryToCard(type, buildCardView(type, state(values)), state(values), telemetry);
  return { badge: view.badge, rows: view.rows.map((row) => row.value), meter: view.meter };
}
/** Telemetry that carries these values of one node. */
const metrics = (id: string, custom: Record<string, unknown>) => ({ node_metrics: { [id]: { custom_metrics: custom } } });

const SETTINGS: [NodeId, Record<string, unknown>, string, string[]][] = [
  ['input', { dev: 'USB Studio Mic (2- Audio)', trim: 3 }, 'SOURCE', ['USB Studio', '+3.0 dB']],
  ['input', { dev: '  ', trim: -2.5 }, 'SOURCE', ['No Device', '−2.5 dB']],
  ['anc_input', { dev: '', delayComp: 2.5, trim: 0 }, 'AUX REF', ['No Device', '2.5 ms', '0.0 dB']],
  ['gate', { thresh: -48, release: 200, lookaheadMs: 20 }, 'ON', ['−48.0 dB', '200 ms', '20 ms']],
  ['gate', { thresh: -36, release: 110, lookaheadMs: 0, bypassed: true }, 'OFF', ['−36.0 dB', '110 ms', 'Off']],
  ['aec', { cancelSpeakerLoop: true, dereverbEnabled: true }, 'ECHO+ROOM', ['Echo + Room', 'Idle']],
  ['aec', { cancelSpeakerLoop: false, dereverbEnabled: true }, 'ROOM', ['Dereverb Only', 'Idle']],
  ['aec', { cancelSpeakerLoop: false }, 'IDLE', ['Standby', 'Idle']],
  ['hpf', { cutoff: 85, slope: '18 dB/oct' }, '85 Hz', ['85 Hz', '18 dB/oct']],
  ['comp', { ratio: 3.5, thresh: -20, makeup: 2.5 }, '3.5:1', ['−20.0 dB', '+2.5 dB']],
  ['comp', { ratio: 2, thresh: -20, makeup: -3 }, '2.0:1', ['−20.0 dB', '−3.0 dB']],
  // In Basic the node works its curve out of the Basic values; the stored one is for Advanced.
  ['comp', { mode: 'basic', yellTame: 70, knee: 8, ratio: 4.5, thresh: -24, makeup: 4 }, '5.4:1', ['−20.2 dB', '+3.0 dB']],
  ['comp', { mode: 'adv', yellTame: 70, knee: 8, ratio: 4.5, thresh: -24, makeup: 4 }, '4.5:1', ['−24.0 dB', '+4.0 dB']],
  ['eq', { bandCount: 10, _activePreset: 'own:p-1' }, '10-BAND', ['10 Bands', 'My preset']],
  ['eq', { gains: [0, 0, 0], _activePreset: null }, '3-BAND', ['3 Bands', 'Custom']],
  ['limiter', { ceiling: -1.5, release: 40 }, '−1.5 dB', ['−1.5 dBFS', '40 ms']],
  ['speech_gate', { backend: 'heuristic', lookaheadMs: 60 }, 'ON', ['Heuristic', '60 ms']],
  ['speech_gate', { gateMode: 'observe' }, 'DETECT ONLY', ['Silero', '120 ms']],
  ['speech_gate', { backend: 'heuristic', lookaheadMs: 60, bypassed: true }, 'OFF', ['Heuristic', '60 ms']],
];

test('a card shows the settings of its node', () => {
  for (const [type, values, badge, rows] of SETTINGS) {
    const shown = card(type, values);
    assert.deepEqual([shown.badge, shown.rows], [badge, rows], `${type} ${JSON.stringify(values)}`);
  }
});

test('every card that is switched off says so in its badge', () => {
  const off = (type: NodeId): (string | undefined)[] => {
    const { badge, badgeClass, badgeColor } = buildCardView(type, { ...createDefaultNodeStates()[type], bypassed: true });
    return [badge, badgeClass, badgeColor];
  };
  for (const type of Object.keys(NODE_CATALOG_META) as NodeId[]) assert.deepEqual(off(type), ['OFF', 'ra-badge--bypassed', undefined], type);
});

test('the gate badge follows the live state, but not while the gate is bypassed', () => {
  const settings = { thresh: -48, release: 200, lookaheadMs: 20 };
  for (const [live, badge] of [['open', 'OPEN'], ['ATTACK', 'OPEN'], ['hold', 'HOLD'], ['closed', 'CLOSED'], ['release', 'CLOSED'], [7, 'ON']]) {
    assert.equal(card('gate', settings, metrics('gate', { gate_state: live })).badge, badge, String(live));
  }
  assert.equal(card('gate', { ...settings, bypassed: true }, metrics('gate', { gate_state: 'OPEN' })).badge, 'OFF');
});

test('the speech gate card says open or closed, a fault and the fallback detector', () => {
  const settings = { backend: 'silero_onnx', lookaheadMs: 120 };
  const live = (custom: Record<string, unknown>) => card('speech_gate', settings, metrics('speech_gate', custom));
  assert.deepEqual([live({ speech_active: true }).badge, live({ speech_active: true }).meter], ['OPEN', { kind: 'gate', open: true }]);
  assert.deepEqual([live({ speech_active: false }).badge, live({ speech_active: false }).meter], ['CLOSED', { kind: 'gate', open: false }]);
  // Only watching: nothing is closed, so the badge says what is heard.
  assert.equal(card('speech_gate', { ...settings, gateMode: 'observe' }, metrics('speech_gate', { speech_active: false })).badge, 'SILENT');
  assert.equal(live({ speech_active: true, vad_fault: true }).badge, 'PROBLEM');
  assert.equal(live({ vad_backend: 'silero_onnx', model_loaded: true }).rows[0], 'Silero');
  assert.equal(live({ vad_backend: 'heuristic', model_loaded: false }).rows[0], 'Heuristic (fallback)');
  assert.equal(card('speech_gate', { backend: 'heuristic' }, metrics('speech_gate', { vad_backend: 'heuristic', model_loaded: false })).rows[0], 'Heuristic');
  assert.equal(live({}).badge, 'ON', 'no decision yet');
});

test('the echo card shows the cancelled echo only while the speaker signal arrives', () => {
  const settings = { cancelSpeakerLoop: true };
  assert.equal(buildCardView('aec', state(settings)).rows[1].label, 'Echo removed:');
  const erle = (custom: Record<string, unknown>) => card('aec', settings, metrics('aec', custom)).rows[1];
  assert.equal(erle({ loopback_active: true, aec_state: 'ADAPTING', erle_db: 12.34 }), '12.3 dB');
  assert.equal(erle({ loopback_active: true, aec_state: 'IDLE_NO_REF', erle_db: 12 }), 'Idle');
  // Switched off, the node still reports the numbers of its last block; they are not of now.
  const off = { node_metrics: { aec: { is_bypassed: true, custom_metrics: { loopback_active: true, erle_db: 12.34 } } } };
  assert.equal(card('aec', settings, off).rows[1], 'Idle');
  assert.equal(erle({ loopback_active: false, erle_db: 12 }), 'Idle');
  assert.equal(erle({ loopback_active: true, erle_db: 'broken' }), 'Idle');
});

test('the level bar of the input follows the peak and stays empty without a usable one', () => {
  const percent = (telemetry: Record<string, unknown>) => card('input', {}, telemetry).meter;
  assert.deepEqual(percent({ node_metrics: { input: { peak_dbfs: -20 } } }), { kind: 'level', percent: 75 });
  assert.deepEqual(percent({ input_peak_dbfs: 6 }), { kind: 'level', percent: 100 });
  assert.deepEqual(percent({ node_metrics: { input: { peak_dbfs: 'loud' } } }), { kind: 'level', percent: 0 });
  assert.deepEqual(percent({}), { kind: 'level', percent: 0 });
});

test('the denoise card says in its own words what the node does', () => {
  const settings = { model: 'dpdfnet2', limit: 28 };
  const cases: [Record<string, unknown> | null, string, string[]][] = [
    [null, '--', ['DPDFNet-2', '--', '28 dB']],
    [{ health: 'not_built' }, 'OFF', ['DPDFNet-2', 'Not in pipeline', '28 dB']],
    [{ health: 'running', engine: 'dpdfnet8' }, 'AI', ['DPDFNet-8', 'Running', '28 dB']],
    [{ health: 'running', engine: 'dpdfnet8', asleep: true }, 'AI', ['DPDFNet-8', 'Resting', '28 dB']],
    [{ health: 'dry', engine: 'inworld' }, 'PAUSED', ['Inworld', 'Paused: PC too slow', '28 dB']],
    [{ health: 'missing_model' }, 'INACTIVE', ['DPDFNet-2', 'Not active', '28 dB']],
    [{ health: 'fault' }, 'PROBLEM', ['DPDFNet-2', 'Problem', '28 dB']],
  ];
  for (const [node, badge, rows] of cases) {
    denoiseStore.status = node ? ({ node } as never) : null;
    const shown = card('denoise', settings);
    assert.deepEqual([shown.badge, shown.rows], [badge, rows], JSON.stringify(node));
  }
  denoiseStore.status = { node: { health: 'missing_model' } } as never;
  assert.equal(buildCardView('denoise', state(settings)).badgeClass, 'ra-badge--warning', 'a missing model is no working node');
  connection.isOffline = true;
  assert.deepEqual(card('denoise', settings).rows, ['DPDFNet-2', '--', '28 dB'], 'an app that is gone has no problem to tell');
  connection.isOffline = false;
  denoiseStore.status = null;
});

test('the output card tells a stream that runs from one that does not', () => {
  const settings = { gain: 2, outputCap: -0.5 };
  const shown = () => card('output', settings);
  outputRouting.masterDevice = '';
  outputRouting.master = null;
  assert.deepEqual([shown().badge, shown().rows], ['NO STREAM', ['None', '+2.0 dB · Cap −0.5']]);
  outputRouting.masterDevice = 'CABLE Input (VB-Audio)';
  assert.deepEqual([shown().badge, shown().rows[0]], ['NOT CONNECTED', 'CABLE Input']);
  outputRouting.master = { state: 'streaming' } as never;
  assert.equal(shown().badge, 'VIRTUAL IN');
  connection.isOffline = true;
  assert.equal(shown().badge, 'NOT CONNECTED', 'without the app nothing arrives there');
  connection.isOffline = false;
  outputRouting.masterDevice = '';
  outputRouting.master = null;
});

/** The health answer of the server: everything well unless a value says otherwise. */
const health = (values: Record<string, unknown> = {}) => summarizeDspHealth(
  { degraded: false, consecutive_errors: 0, bypassed_nodes: [], failing_nodes: [], faulted_nodes: [], ...values },
  { count: 0, last_error: '' },
);

test('without a health answer the pill is hidden, and a broken one reads as no fault', () => {
  assert.equal(summarizeDspHealth(null, null), null);
  assert.equal(healthPillView(null).visible, false);
  const broken = summarizeDspHealth({ bypassed_nodes: 'gate', failing_nodes: [7, ''], faulted_nodes: [null], consecutive_errors: 'x' }, { count: 'many', last_error: 3 });
  assert.deepEqual(broken, { degraded: false, consecutive: 0, bypassed: [], failing: [], faulted: [], errorCount: 0, lastError: '' });
  assert.equal(nodeFaultState(null, 'gate'), 'ok');
});

test('the pill says all OK, counts the faults or counts the filters with a problem', () => {
  const pill = (summary: ReturnType<typeof health>) => [healthPillView(summary).stateClass, healthPillView(summary).label];
  assert.deepEqual(pill(health()), ['is-ok', 'All OK']);
  const faults = summarizeDspHealth({ degraded: false }, { count: 3, last_error: 'gate: boom' });
  assert.deepEqual(pill(faults), ['is-warn', 'Errors: 3']);
  assert.match(healthPillView(faults).title, /^Errors since the start: 3\..*\nLast error: gate: boom$/);
  const degraded = health({ degraded: true, bypassed_nodes: ['gate (audition)'], failing_nodes: ['hpf'], consecutive_errors: 2 });
  assert.deepEqual(pill(degraded), ['is-degraded', 'Filter problem (2)']);
  assert.match(healthPillView(degraded).title, /errors: Noise Gate \(audition\)\. Tried again .*\nErrors now: High-Pass Filter\nErrors in a row: 2/);
  assert.deepEqual(pill(health({ degraded: true })), ['is-degraded', 'Filter problem']);
});

test('a node is marked as bypassed, failing or recovered, and not when it is switched off', () => {
  const faulted = [
    { node_id: 'gate', total_failures: 4, last_error: 'boom' },
    { node_id: 'eq', total_failures: 1, active: false },
  ];
  const summary = health({ bypassed_nodes: ['hpf'], failing_nodes: ['comp'], faulted_nodes: faulted });
  const states = ['hpf', 'comp', 'gate', 'eq', 'aec'].map((id) => nodeFaultState(summary, id));
  assert.deepEqual(states, ['bypassed', 'failing', 'recovered', 'ok', 'ok']);
  assert.deepEqual(states.map(nodeFaultBadgeText), ['SWITCHED OFF', 'PROBLEM', 'RECOVERED', '', '']);
  assert.equal(nodeFaultTooltip(summary, 'gate'), 'Works again. Errors since the start: 4.\nLast error: boom');
  assert.equal(nodeFaultTooltip(summary, 'aec'), 'No errors reported for this filter.');
});
