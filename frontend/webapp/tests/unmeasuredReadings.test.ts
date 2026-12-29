// The live cards show dashes and unlit lamps for what nothing measured, and promise nothing.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { AecUiConstants } from '../src/constants/aecUiConstants.ts';
import { aecDiagView } from '../src/workstation/aecDiagView.ts';
import { ioMeterView } from '../src/workstation/ioMeterView.ts';
import { limiterGuardText } from '../src/workstation/limiterGuardText.ts';
import './appHarness.ts';
import { mountComponent, type PageNode } from './mountComponent.ts';
import { panelPart } from './nodePanels.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { liveValues } = await import('../src/workstation/telemetryFeed.ts');

const packet = (node: string, metrics: Record<string, unknown>, isBypassed = false): Record<string, unknown> => ({
  node_metrics: { [node]: { is_bypassed: isBypassed, custom_metrics: metrics } },
});

/** A card while the app sends this packet. */
async function card(name: string, props: Record<string, unknown>, telem: Record<string, unknown> | null): Promise<PageNode> {
  Object.assign(connection, { online: true, isOffline: false });
  Object.assign(liveValues, { latestTelemetry: telem, telemetryAtMs: performance.now() });
  return mountComponent(await panelPart(name), props).page;
}

test('the echo card is all dashes without a reading of a running node', () => {
  const working = { [AecUiConstants.TELEM_LOOPBACK_ACTIVE]: true, [AecUiConstants.TELEM_ERLE_DB]: 12 };
  for (const telem of [null, {}, packet('aec', {}), packet('aec', working, true)]) {
    const view = aecDiagView(telem);
    assert.deepEqual([view.loop, view.erle, view.howl, view.dereverb], ['-- dBFS', '-- dB', '--', '-- dB']);
    assert.deepEqual([view.loopClass, view.doubleTalkClass, view.howlClass], ['', '', '']);
  }
});

test('the echo card shows what was measured', () => {
  const view = aecDiagView(packet('aec', { [AecUiConstants.TELEM_LOOPBACK_ACTIVE]: true, [AecUiConstants.TELEM_ERLE_DB]: 12 }));
  assert.deepEqual([view.loopLed, view.erle, view.doubleTalk, view.howl], ['LOOP ACTIVE', '12.0 dB', 'ADAPTING FILTER', 'CLEAR']);
  assert.deepEqual([view.loopClass, view.howlClass], ['is-active', 'is-active']);
  const idle = aecDiagView(packet('aec', { [AecUiConstants.TELEM_LOOPBACK_ACTIVE]: false }));
  assert.deepEqual([idle.erle, idle.doubleTalkClass], ['-- (Idle)', '']);
});

test('the level meter calls nothing safe before it measured something', () => {
  const none = ioMeterView(null, 'input');
  assert.deepEqual([none.peak, none.rms, none.led, none.ledClass], ['-- dBFS', '-- dBFS', 'NO READING', '']);
  const quiet = ioMeterView({ input_peak_dbfs: -20, input_rms_dbfs: -32 }, 'input');
  assert.deepEqual([quiet.peak, quiet.rms, quiet.led, quiet.ledClass], ['−20.0 dBFS', '−32.0 dBFS', 'SAFE', 'is-active']);
  assert.equal(ioMeterView({ output_peak_dbfs: 0 }, 'output').led, 'CLIPPING');
});

test('the badge of the limiter follows its state', () => {
  const state = { isBypassed: false, isMeasured: true, isLimiting: false, gainReductionDb: 3.25 };
  assert.equal(limiterGuardText(state), 'Below the ceiling');
  assert.equal(limiterGuardText({ ...state, isLimiting: true }), 'Scream Blocked (−3.3 dB)');
  assert.equal(limiterGuardText({ ...state, isMeasured: false }), 'No reading');
  assert.equal(limiterGuardText({ ...state, isBypassed: true, isLimiting: true }), 'Limiter is off');
});

test('the limiter card says what the limiter measured, and nothing before that', async () => {
  const props = { ceiling: -1, lookahead: 5, isBypassed: false };
  const none = await card('RaLimiterGuardCard', props, null);
  assert.equal(none.find('#ra-scream-blocked-text').textContent, 'No reading');
  assert.deepEqual(none.find('#ra-scream-live-bar').attrs.style, { width: '0' });
  const limiting = packet('limiter', { is_limiting: true, gain_reduction_db: -4, output_true_peak_dbtp: -1 });
  assert.equal((await card('RaLimiterGuardCard', props, limiting)).find('#ra-scream-blocked-text').textContent, 'Scream Blocked (−4.0 dB)');
});

test('the compressor card shows no setting as a measurement', async () => {
  const page = await card('RaCompNormalizerCard', { targetVolume: 3 }, null);
  for (const id of ['whisper-val', 'scream-val']) assert.equal(page.find(`#ra-telem-${id}`).textContent, '-- dB', id);
  assert.equal(page.find('#ra-norm-status-pill').textContent, '● No reading');
  assert.deepEqual(page.find('#ra-norm-live-bar').attrs.style, { width: '0' });
});

test('the gate card marks the noise floor only once it is measured', async () => {
  const reading = { gate_state: 'CLOSED', input_env_dbfs: -60, gain_reduction_db: 0 };
  const marks = async (adv: boolean, metrics: object): Promise<number> => (
    (await card('RaGateLiveCard', { nodeState: { bypassed: false }, adv }, packet('gate', { ...metrics }))).findAll('#ra-gate-live-floor-marker').length
  );
  assert.deepEqual([await marks(true, reading), await marks(true, { ...reading, ambient_floor_dbfs: -70 })], [0, 1]);
  assert.equal(await marks(false, { ...reading, ambient_floor_dbfs: -70 }), 0);
});

test('the microphone card names the DC blocker only while it is on', async () => {
  const foot = async (isDcBlocked: boolean): Promise<string> => (
    (await card('RaIoLiveMeter', { nodeId: 'input', adv: true, isDcBlocked }, null)).find('.ra-io-meter__foot').textContent
  );
  assert.match(await foot(true), /5 Hz High-Pass Conditioning/);
  assert.match(await foot(false), /DC blocker is off/);
});

test('no card promises anything', async () => {
  for (const telem of [null, { output_peak_dbfs: -20, output_rms_dbfs: -30 }]) {
    const limiter = await card('RaLimiterGuardCard', { ceiling: -1, lookahead: 5, isBypassed: false }, telem);
    const comp = await card('RaCompNormalizerCard', { targetVolume: 3 }, telem);
    assert.doesNotMatch(limiter.textContent + comp.textContent, /Guaranteed|Zero Clip|Ceiling Protected|Uniform Output/);
  }
});
