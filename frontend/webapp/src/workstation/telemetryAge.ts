// Watches the age of the telemetry for as long as a component shows it.
import { computed, onBeforeUnmount, onMounted, ref, type ComputedRef } from 'vue';
import { TELEMETRY_AGE_CHECK_MS, TELEMETRY_STALE_MS } from '../constants/pollingConstants';
import { usePolling } from './polling';
import { isTelemetryFresh } from './telemetryFreshness';

/** True while packets keep coming. */
export function useTelemetryFreshness(packetMs: () => number): ComputedRef<boolean> {
  const nowMs = ref(performance.now());
  const shownMs = ref(0);
  function onVisibility(): void {
    if (document.hidden) return;
    shownMs.value = performance.now();
    nowMs.value = shownMs.value;
  }
  usePolling(() => (nowMs.value = performance.now()), TELEMETRY_AGE_CHECK_MS);
  onMounted(() => document.addEventListener('visibilitychange', onVisibility));
  onBeforeUnmount(() => document.removeEventListener('visibilitychange', onVisibility));
  return computed(() => isTelemetryFresh({ packetMs: packetMs(), shownMs: shownMs.value, nowMs: nowMs.value }, TELEMETRY_STALE_MS));
}
