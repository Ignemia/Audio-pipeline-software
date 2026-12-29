// Is the newest telemetry recent enough to show as live?

/** What the age of the live values is judged from. */
export interface TelemetryAge {
  /** When the newest packet arrived. */
  packetMs: number;
  /** When the page was last brought back into view; a hidden page gets no packets. */
  shownMs: number;
  nowMs: number;
}

/** Time while the page was hidden does not count, so coming back shows no false "offline". */
export function isTelemetryFresh({ packetMs, shownMs, nowMs }: TelemetryAge, staleMs: number): boolean {
  if (packetMs <= 0) return false;
  return nowMs - Math.max(packetMs, shownMs) <= staleMs;
}

/** What a change of visibility does to the grace time. */
export interface VisibilityGraceUpdate {
  /** New grace timestamp to adopt when the page becomes visible, or null to keep unchanged. */
  shownMs: number | null;
  /** Whether live telemetry was still fresh when the page became hidden. */
  wasFreshWhenHidden: boolean;
}

/** Grant the visibility grace window only when telemetry was still live when the page hid. */
export function updateVisibilityGrace(
  isHidden: boolean,
  packetMs: number,
  nowMs: number,
  staleMs: number,
  wasFreshWhenHidden: boolean,
): VisibilityGraceUpdate {
  if (isHidden) {
    return {
      shownMs: null,
      wasFreshWhenHidden: isTelemetryFresh({ packetMs, shownMs: 0, nowMs }, staleMs),
    };
  }
  return {
    shownMs: wasFreshWhenHidden ? nowMs : null,
    wasFreshWhenHidden: false,
  };
}
