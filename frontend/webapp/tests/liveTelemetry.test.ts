import assert from 'node:assert/strict';
import { test } from 'node:test';
import { compMetrics, limiterMetrics } from '../src/workstation/liveTelemetry.ts';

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
