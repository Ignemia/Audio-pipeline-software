// The test sound of the echo canceller: worked out without a sound device.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { AecEchoTestBurstPlayer as Burst } from '../src/audio/AecEchoTestBurstPlayer.ts';

test('the burst lasts its time, stays below its level and fades out', () => {
  const samples = Burst.renderBurst(48000);
  assert.equal(samples.length, 48000 * Burst.DURATION_SEC);
  assert.equal(samples[0], 0);
  assert.ok(samples.every((value) => Math.abs(value) <= Burst.SIGNAL_LEVEL + 1e-6));
  assert.ok(Math.abs(samples[samples.length - 1]) < 0.001);
  assert.ok(samples.slice(48000, 49000).some((value) => value !== 0));
});
