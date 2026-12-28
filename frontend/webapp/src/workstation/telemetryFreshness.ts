// Is the newest telemetry recent enough to show as live?

export interface TelemetryAge {
  /** When the newest packet arrived. */
  packetMs: number;
  /** When the page was last brought back into view; a hidden page gets no packets. */
  shownMs: number;
  nowMs: number;
}

/** Time while the page was hidden does not count, so coming back shows no false "offline". */
export function isTelemetryFresh({ packetMs, shownMs, nowMs }: TelemetryAge, staleMs: number): boolean {
  return nowMs - Math.max(packetMs, shownMs) <= staleMs;
}
