// The three readings of the status bar as text.
import { withMinusSign } from './minusSign.ts';
import { NO_VALUE } from './statsView.ts';

/** The total delay of the voice; the app sends 0 while no sound runs. */
export function voiceDelayText(delayMs: number): string {
  return delayMs > 0 ? `${Math.round(delayMs)} ms` : NO_VALUE;
}

/** The peak level of what is monitored; empty before the first packet. */
export function outputPeakText(peakDb: number | null): string {
  return peakDb === null ? '' : withMinusSign(`${peakDb.toFixed(1)} dB`);
}

/** How long the filters take for one block; empty before the first packet. */
export function filterTimeText(dspUs: number | null): string {
  if (dspUs === null) return '';
  return dspUs >= 1000 ? `${(dspUs / 1000).toFixed(2)} ms` : `${dspUs.toFixed(0)} µs`;
}
