// The page shows live numbers only while packets keep coming.
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { isTelemetryFresh, updateVisibilityGrace } from '../src/workstation/telemetryFreshness.ts';

const STALE_MS = 2000;

test('a recent packet is live and an old one is not', () => {
  assert.equal(isTelemetryFresh({ packetMs: 9000, shownMs: 0, nowMs: 10000 }, STALE_MS), true);
  assert.equal(isTelemetryFresh({ packetMs: 5000, shownMs: 0, nowMs: 10000 }, STALE_MS), false);
});

test('missing telemetry (packetMs <= 0) is never live even with a visibility grace timestamp', () => {
  assert.equal(isTelemetryFresh({ packetMs: 0, shownMs: 60000, nowMs: 60100 }, STALE_MS), false);
  assert.equal(isTelemetryFresh({ packetMs: -10, shownMs: 60000, nowMs: 60100 }, STALE_MS), false);
});

test('a page that was hidden while live gets time to hear from the server again', () => {
  const hidden = updateVisibilityGrace(true, 1000, 1500, STALE_MS, false);
  assert.equal(hidden.wasFreshWhenHidden, true);
  const visible = updateVisibilityGrace(false, 1000, 60000, STALE_MS, hidden.wasFreshWhenHidden);
  assert.equal(visible.shownMs, 60000);
  assert.equal(isTelemetryFresh({ packetMs: 1000, shownMs: visible.shownMs!, nowMs: 60100 }, STALE_MS), true);
  assert.equal(isTelemetryFresh({ packetMs: 1000, shownMs: visible.shownMs!, nowMs: 63000 }, STALE_MS), false);
});

test('switching tabs never resurrects already-stale telemetry', () => {
  const hidden = updateVisibilityGrace(true, 1000, 10000, STALE_MS, false);
  assert.equal(hidden.wasFreshWhenHidden, false);
  const visible = updateVisibilityGrace(false, 1000, 60000, STALE_MS, hidden.wasFreshWhenHidden);
  assert.equal(visible.shownMs, null);
  assert.equal(isTelemetryFresh({ packetMs: 1000, shownMs: 0, nowMs: 60000 }, STALE_MS), false);
});

test('everything that shows a live value reads the one that ages', () => {
  const folder = new URL('../src/components/', import.meta.url);
  const names = readdirSync(folder, { recursive: true, encoding: 'utf8' }).filter((name) => name.endsWith('.vue'));
  const unaged = names.filter((name) => readFileSync(new URL(name.replaceAll('\\', '/'), folder), 'utf8').includes('latestTelemetry'));
  assert.ok(names.length > 50);
  assert.deepEqual(unaged, []);
});
