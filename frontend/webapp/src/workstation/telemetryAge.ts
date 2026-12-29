// The live values of the page: the newest packet, for as long as packets keep coming.
import { computed, ref } from 'vue';
import { TELEMETRY_AGE_CHECK_MS, TELEMETRY_STALE_MS } from '../constants/pollingConstants';
import { useListener } from './listener';
import { usePolling } from './polling';
import { isTelemetryFresh, updateVisibilityGrace } from './telemetryFreshness';
import { bridge } from './wsState';

const nowMs = ref(performance.now());
const shownMs = ref(0); // when the page came back into view
let wasFreshWhenHidden = false;

const isFresh = computed(() => (
  isTelemetryFresh({ packetMs: bridge.telemetryAtMs, shownMs: shownMs.value, nowMs: nowMs.value }, TELEMETRY_STALE_MS)
));

/**
 * The newest packet, or null once it is old or the app stopped answering. Everything that shows a
 * live value reads this, so that no last value can stay on screen as if it were measured now.
 */
export const liveTelemetry = computed(() => (
  bridge.online && !bridge.isOffline && isFresh.value ? bridge.latestTelemetry : null
));

/** Compare the age of the newest packet with the time now. */
export function checkTelemetryAge(): void {
  nowMs.value = performance.now();
}

/** Note when the page is hidden or comes back; a hidden page gets no packets. */
function onVisibility(): void {
  const now = performance.now();
  const next = updateVisibilityGrace(document.hidden, bridge.telemetryAtMs, now, TELEMETRY_STALE_MS, wasFreshWhenHidden);
  wasFreshWhenHidden = next.wasFreshWhenHidden;
  if (next.shownMs !== null) shownMs.value = next.shownMs;
  if (!document.hidden) nowMs.value = now;
}

/** Watch the age for as long as the app is open. */
export function useTelemetryAge(): void {
  usePolling(checkTelemetryAge, TELEMETRY_AGE_CHECK_MS);
  useListener(document, 'visibilitychange', onVisibility);
}
