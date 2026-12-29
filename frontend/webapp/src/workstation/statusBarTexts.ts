// The readings of the status bar as text, and what stands there without them.
import { withMinusSign } from './minusSign.ts';
import { type NodeDelay, sumOfDelays } from './nodeDelays.ts';
import { NO_VALUE } from './statsView.ts';

export const CONNECTING_TEXT = 'Connecting…'; // before the first answer of the app
export const NO_ANSWER_TEXT = 'The app does not answer';
export const NO_ANSWER_HELP = 'Check that the app is still running, and start it again if it is not. This page then connects by itself.';

/** The total delay of the voice; the app sends 0 while no sound runs. */
export function voiceDelayText(delayMs: number): string {
  return delayMs > 0 ? `${Math.round(delayMs)} ms` : NO_VALUE;
}

/** The total delay; while no sound runs, what the filters will add up to, when the app knows it. */
export function totalDelayText(delayMs: number, rows: readonly NodeDelay[]): string {
  if (delayMs > 0 || rows.length === 0) return voiceDelayText(delayMs);
  const sumMs = sumOfDelays(rows);
  return Math.round(sumMs) > 0 ? `about ${voiceDelayText(sumMs)}` : '0 ms'; // filters that add nothing
}

/** The peak level of what is monitored; a dash without live values. */
export function outputPeakText(peakDb: number | null): string {
  return peakDb === null ? NO_VALUE : withMinusSign(`${peakDb.toFixed(1)} dB`);
}

/** How long the filters take for one block; a dash without live values. */
export function filterTimeText(dspUs: number | null): string {
  if (dspUs === null) return NO_VALUE;
  return dspUs >= 1000 ? `${(dspUs / 1000).toFixed(2)} ms` : `${dspUs.toFixed(0)} µs`;
}
