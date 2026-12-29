// Watches the age of the telemetry for as long as a component shows it.
import { computed, ref, type ComputedRef } from 'vue';
import { TELEMETRY_AGE_CHECK_MS, TELEMETRY_STALE_MS } from '../constants/pollingConstants';
import { useListener } from './listener';
import { usePolling } from './polling';
import { isTelemetryFresh, updateVisibilityGrace } from './telemetryFreshness';

/** True while packets keep coming. */
export function useTelemetryFreshness(packetMs: () => number): ComputedRef<boolean> {
  const nowMs = ref(performance.now());
  const shownMs = ref(0);
  let wasFreshWhenHidden = false;
  /** Note when the page is hidden or comes back. */
  function onVisibility(): void {
    const now = performance.now();
    const next = updateVisibilityGrace(document.hidden, packetMs(), now, TELEMETRY_STALE_MS, wasFreshWhenHidden);
    wasFreshWhenHidden = next.wasFreshWhenHidden;
    if (next.shownMs !== null) shownMs.value = next.shownMs;
    if (!document.hidden) nowMs.value = now;
  }
  usePolling(() => (nowMs.value = performance.now()), TELEMETRY_AGE_CHECK_MS);
  useListener(document, 'visibilitychange', onVisibility);
  return computed(() => isTelemetryFresh({ packetMs: packetMs(), shownMs: shownMs.value, nowMs: nowMs.value }, TELEMETRY_STALE_MS));
}
