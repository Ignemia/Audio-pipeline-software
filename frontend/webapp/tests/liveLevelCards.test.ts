// "Your level" in the Basic views of the compressor and the limiter shows a measured level or none.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import './appHarness.ts';
import { mountComponent, type PageNode } from './mountComponent.ts';

const { default: RaCompNormalizerCard } = await import('../src/components/panels/RaCompNormalizerCard.vue');
const { default: RaLimiterGuardCard } = await import('../src/components/panels/RaLimiterGuardCard.vue');
const { connection } = await import('../src/workstation/connection.ts');
const { liveValues } = await import('../src/workstation/telemetryFeed.ts');

const frames: (() => void)[] = [];
Object.assign(globalThis, { requestAnimationFrame: (run: () => void) => frames.push(run), cancelAnimationFrame: () => {} });
beforeEach(() => Object.assign(connection, { online: true, isOffline: false }));

/** The card with this packet, some frames later. */
function shown(card: object, props: Record<string, unknown>, packet: Record<string, unknown> | null): PageNode {
  Object.assign(liveValues, { latestTelemetry: packet, telemetryAtMs: performance.now() });
  const { page } = mountComponent(card, props);
  for (const run of frames.splice(0)) run();
  return page;
}
const level = (page: PageNode): string => page.find('.ra-level-row__value').textContent;
const width = (page: PageNode, bar: string): number => parseFloat((page.find(bar).attrs.style as { width?: string } | undefined)?.width ?? 'NaN');
const LIMITER = { ceiling: -1, lookahead: 2, isBypassed: false };

test('without a measurement the bars are empty', () => {
  for (const packet of [null, {}]) {
    const comp = shown(RaCompNormalizerCard, { targetVolume: 0, whisperBoost: 4, yellTame: 40 }, packet);
    assert.deepEqual([width(comp, '#ra-norm-live-bar'), level(comp)], [0, '-- dB']);
    const limiter = shown(RaLimiterGuardCard, LIMITER, packet);
    assert.deepEqual([width(limiter, '#ra-scream-live-bar'), level(limiter)], [0, '-- dB']);
    assert.match(limiter.textContent, /No reading/);
  }
});

test('a measured level fills the bars', () => {
  const comp = shown(RaCompNormalizerCard, { targetVolume: 0 }, { node_metrics: { comp: { custom_metrics: { output_dbfs: -18, gain_reduction_db: -3 } } } });
  assert.ok(width(comp, '#ra-norm-live-bar') > 0);
  assert.equal(level(comp), '−18.0 dB');
  assert.match(comp.textContent, /Compressing/);
  const limiter = shown(RaLimiterGuardCard, LIMITER, { output_peak_dbfs: -6 });
  assert.equal(level(limiter), '−6.0 dB');
  assert.match(limiter.textContent, /Below the ceiling/);
});

test('the limiter counts as at work at its ceiling, and never when it is off', () => {
  const packet = { node_metrics: { limiter: { custom_metrics: { output_true_peak_dbtp: -1, gain_reduction_db: -2.5 } } } };
  assert.match(shown(RaLimiterGuardCard, LIMITER, packet).textContent, /Scream Blocked \(−2\.5 dB\)/);
  assert.match(shown(RaLimiterGuardCard, { ...LIMITER, isBypassed: true }, packet).textContent, /Limiter is off/);
});

test('the limiter badge is green below the ceiling, neutral when off and names no reduction of nothing', () => {
  const badge = (props: Record<string, unknown>, packet: Record<string, unknown>): PageNode => shown(RaLimiterGuardCard, props, packet).find('#ra-scream-blocked-badge');
  const states = (node: PageNode): boolean[] => ['is-ok', 'is-active'].map((name) => node.classList.contains(name));
  assert.deepEqual(states(badge(LIMITER, { output_peak_dbfs: -6 })), [true, false]);
  assert.deepEqual(states(badge({ ...LIMITER, isBypassed: true }, { output_peak_dbfs: -6 })), [false, false]);
  const atCeiling = badge(LIMITER, { output_peak_dbfs: -1 });
  assert.deepEqual(states(atCeiling), [false, true]);
  assert.match(atCeiling.textContent, /At the ceiling/);
});
