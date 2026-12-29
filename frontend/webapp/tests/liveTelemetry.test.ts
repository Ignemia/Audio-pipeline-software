import assert from 'node:assert/strict';
import { test } from 'node:test';
import { compMetrics, gateMetrics, ioReadings, limiterMetrics } from '../src/workstation/liveTelemetry.ts';

function packet(isBypassed: boolean): Record<string, unknown> {
  const node = { is_bypassed: isBypassed, custom_metrics: { is_limiting: true } };
  return { node_metrics: { comp: node, limiter: node } };
}

test('a bypassed node shows none of the values of its last block', () => {
  assert.equal(compMetrics(packet(true)), null);
  assert.equal(limiterMetrics(packet(true)), null);
});

test('a running node shows its values', () => {
  assert.deepEqual(compMetrics(packet(false)), { is_limiting: true });
  assert.deepEqual(limiterMetrics(packet(false)), { is_limiting: true });
});

test('the gate shows a state only when a running gate reported one', () => {
  const measured = { gate_state: 'open', input_env_dbfs: -30 };
  /** A packet with the gate's values. */
  const gatePacket = (isBypassed: boolean): Record<string, unknown> => ({
    input_rms_dbfs: -10,
    node_metrics: { gate: { is_bypassed: isBypassed, custom_metrics: measured } },
  });
  assert.deepEqual(gateMetrics(gatePacket(false)), measured);
  assert.equal(gateMetrics(gatePacket(true)), null);
  assert.equal(gateMetrics({ input_rms_dbfs: -10, node_metrics: {} }), null);
  assert.equal(gateMetrics(null), null);
});

test('DC offset and headroom show dashes instead of an old reading', () => {
  assert.deepEqual(ioReadings({ dc_offset_est: 0.0000021, headroom_db: 3.25 }), { dc: '0.000002', headroom: '3.3 dB' });
  assert.deepEqual(ioReadings({}), { dc: '--', headroom: '-- dB' });
});
