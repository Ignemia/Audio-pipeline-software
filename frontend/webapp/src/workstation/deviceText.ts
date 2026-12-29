// How a sample rate and an audio device read in the lists.
import { APP_SAMPLE_RATE } from '../constants/audioConstants.ts';

/** "48 kHz" or "44.1 kHz"; without a known rate it is the app's own 48 kHz. */
export function formatSampleRate(hz: number | undefined): string {
  const rate = Number(hz || APP_SAMPLE_RATE);
  return `${(rate / 1000).toFixed(rate % 1000 === 0 ? 0 : 1)} kHz`;
}

/** A device with its rate, when that is known, and a star on the default one. */
export function deviceText(name: string, hz: number | undefined, isDefault: unknown): string {
  const rate = hz ? ` (${formatSampleRate(hz)})` : '';
  return `${name}${rate}${isDefault ? ' ★' : ''}`;
}
