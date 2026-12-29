// The live cards show dashes and unlit lamps for what nothing measured, and promise nothing.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { AecUiConstants } from '../src/constants/aecUiConstants.ts';
import { aecDiagView } from '../src/workstation/aecDiagView.ts';
import { ioMeterView } from '../src/workstation/ioMeterView.ts';
import { limiterGuardText } from '../src/workstation/limiterGuardText.ts';

const packet = (node: string, metrics: Record<string, unknown>, isBypassed = false): Record<string, unknown> => ({
  node_metrics: { [node]: { is_bypassed: isBypassed, custom_metrics: metrics } },
});
const panel = (name: string): string => readFileSync(new URL(`../src/components/panels/${name}.vue`, import.meta.url), 'utf8');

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
  assert.deepEqual([quiet.peak, quiet.rms, quiet.led, quiet.ledClass], ['-20.0 dBFS', '-32.0 dBFS', 'SAFE', 'is-active']);
  assert.equal(ioMeterView({ output_peak_dbfs: 0 }, 'output').led, 'CLIPPING');
});

test('the badge of the limiter follows its state', () => {
  const state = { isBypassed: false, isMeasured: true, isLimiting: false, gainReductionDb: 3.25 };
  assert.equal(limiterGuardText(state), 'Below the ceiling');
  assert.equal(limiterGuardText({ ...state, isLimiting: true }), 'Scream Blocked (-3.3 dB)');
  assert.equal(limiterGuardText({ ...state, isMeasured: false }), 'No reading');
  assert.equal(limiterGuardText({ ...state, isBypassed: true, isLimiting: true }), 'Limiter is off');
});

// node --test cannot load a component, so what is only in a template is checked in the sources.
test('the dialogs show no setting as a measurement and give no guarantee', () => {
  assert.doesNotMatch(panel('RaLimiterGuardCard'), /Guaranteed|Zero Clip|Ceiling Protected/);
  assert.match(panel('RaLimiterGuardCard'), /limiterReading\(telem\)/);
  assert.doesNotMatch(panel('RaCompNormalizerCard'), /yellTame \*|Uniform Output/);
  assert.match(panel('RaGateLiveCard'), /v-if="adv && places\.floor !== null"/);
  assert.match(panel('RaIoLiveMeter'), /isDcBlocked \? '5 Hz High-Pass Conditioning' : 'DC blocker is off'/);
});
