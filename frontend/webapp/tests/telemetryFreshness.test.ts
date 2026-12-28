// Stats shows numbers only while packets keep coming.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { isTelemetryFresh } from '../src/workstation/telemetryFreshness.ts';

const STALE_MS = 2000;

test('a recent packet is live and an old one is not', () => {
  assert.equal(isTelemetryFresh({ packetMs: 9000, shownMs: 0, nowMs: 10000 }, STALE_MS), true);
  assert.equal(isTelemetryFresh({ packetMs: 5000, shownMs: 0, nowMs: 10000 }, STALE_MS), false);
});

test('a page that was hidden gets time to hear from the server again', () => {
  assert.equal(isTelemetryFresh({ packetMs: 1000, shownMs: 60000, nowMs: 60100 }, STALE_MS), true);
  assert.equal(isTelemetryFresh({ packetMs: 1000, shownMs: 60000, nowMs: 63000 }, STALE_MS), false);
});
