import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ioTexts } from '../src/workstation/liveTelemetry.ts';
import { compReading, gateReading, limiterReading, readIo, speechGateReading } from '../src/workstation/nodeReadings.ts';

function packet(isBypassed: boolean): Record<string, unknown> {
  const node = { is_bypassed: isBypassed, custom_metrics: { is_limiting: true, gain_reduction_db: -3, output_dbfs: 'loud' } };
  return { node_metrics: { comp: node, limiter: node } };
}

test('a bypassed node shows none of the values of its last block', () => {
  assert.equal(compReading(packet(true)), null);
  assert.equal(limiterReading(packet(true)), null);
});

test('a running node shows its values', () => {
  const limiter = limiterReading(packet(false));
  assert.deepEqual([limiter?.isLimiting, limiter?.gainReductionDb, limiter?.headroomDb], [true, -3, null]);
  const comp = compReading(packet(false));
  assert.deepEqual([comp?.isCompressing, comp?.gainReductionDb, comp?.outputDbfs], [false, -3, null]);
});

test('the gate shows a state only when a running gate reported one', () => {
  const measured = { gate_state: 'open', input_env_dbfs: -30 };
  /** A packet with the gate's values. */
  const gatePacket = (isBypassed: boolean): Record<string, unknown> => ({
    input_rms_dbfs: -10,
    node_metrics: { gate: { is_bypassed: isBypassed, custom_metrics: measured } },
  });
  const gate = gateReading(gatePacket(false));
  assert.deepEqual([gate?.state, gate?.inputEnvDbfs, gate?.ambientFloorDbfs, gate?.isCalibrating], ['OPEN', -30, null, false]);
  assert.equal(gateReading(gatePacket(true)), null);
  assert.equal(gateReading({ input_rms_dbfs: -10, node_metrics: {} }), null);
  assert.equal(gateReading(null), null);
});

test('DC offset and headroom show dashes instead of an old reading', () => {
  assert.deepEqual(ioTexts(0.0000021, 3.25), { dc: '0.000002', headroom: '3.3 dB' });
  assert.deepEqual(ioTexts(null, null), { dc: '--', headroom: '-- dB' });
  assert.deepEqual(readIo({}), { dcOffset: null, headroomDb: null, clippedSamples: 0, isClipping: false, isCapEngaged: false });
});

test('the speech gate counts as silent and complete until it says otherwise', () => {
  const read = (metrics: Record<string, unknown>) => speechGateReading({ node_metrics: { speech_gate: { custom_metrics: metrics } } });
  const { state, isModelMissing, isActive, isLevelGateOpen } = read({})!;
  assert.deepEqual([state, isModelMissing, isActive, isLevelGateOpen], ['SILENT', false, null, null]);
  assert.equal(read({ model_loaded: false })?.isModelMissing, true);
  assert.equal(speechGateReading({}), null);
  // Switched off, the values are those of its last block; a faulted gate is skipped too and must say so.
  const skipped = (metrics: Record<string, unknown>) =>
    speechGateReading({ node_metrics: { speech_gate: { is_bypassed: true, custom_metrics: metrics } } });
  assert.equal(skipped({ speech_active: true, input_level_dbfs: -20 }), null);
  assert.equal(skipped({ vad_fault: true })?.hasFault, true);
});
