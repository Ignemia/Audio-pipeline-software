// EQ band helpers: log frequency grid, Hz formatting and parsing, gain resampling.
import { EQ_MAX_HZ, EQ_MIN_HZ, EQ_SPACING_HZ, MAX_BANDS, MIN_BANDS, NAMED_BANDS } from '../constants/eqLimits.ts';
import { clampNumber } from '../../../shared/src/types/common.ts';

const GAIN_STEPS_PER_DB = 10;

/** A frequency in Hz, from 1000 on in k. */
export function formatHz(hz: number): string {
  if (hz >= 1000) {
    const kilohertz = hz / 1000;
    return (kilohertz % 1 === 0 ? kilohertz.toFixed(0) : kilohertz.toFixed(1)) + 'k';
  }
  return Math.round(hz).toString();
}

/** A frequency with its unit, for screen readers. */
export function spokenHz(hz: number): string {
  const text = formatHz(hz);
  return text.endsWith('k') ? `${text.slice(0, -1)} kHz` : `${text} Hz`;
}

const GROUPED_HZ = /^\d{1,2},\d{3}\D*$/; // "12,500 Hz": the comma groups the thousands

/** Reads typed text such as "80", "80 Hz", "1.2k" or "1,2k", kept inside the range; null when it names no frequency. */
export function parseHz(input: string): number | null {
  const typed = input.trim().toLowerCase();
  const isKilohertz = typed.includes('k');
  const plain = !isKilohertz && GROUPED_HZ.test(typed) ? typed.replace(',', '') : typed.replace(',', '.');
  const hz = parseFloat(plain.replace(/[^\d.]/g, '')) * (isKilohertz ? 1000 : 1);
  return hz > 0 ? clampNumber(Math.round(hz), EQ_MIN_HZ, EQ_MAX_HZ) : null;
}

/** The frequency meant by the text of a band box; unchanged or unreadable text keeps the unrounded value. */
export function typedFrequency(current: number, text: string): number {
  return text.trim() === formatHz(current) ? current : parseHz(text) ?? current;
}

/** A gain rounded to the step the faders and points move in, 0.1 dB. */
export function roundGain(db: number): number {
  return Math.round(db * GAIN_STEPS_PER_DB) / GAIN_STEPS_PER_DB;
}

/** The gains of a curve at other frequencies, straight between its points on the log axis. */
export function resampleGains(oldFreqs: number[], oldGains: number[], newFreqs: number[]): number[] {
  if (oldFreqs.length === 0 || oldGains.length === 0) return new Array<number>(newFreqs.length).fill(0);
  const out: number[] = [];
  for (const frequency of newFreqs) {
    let gainDb = 0;
    if (frequency <= oldFreqs[0]) gainDb = oldGains[0];
    else if (frequency >= oldFreqs[oldFreqs.length - 1]) gainDb = oldGains[oldGains.length - 1];
    else {
      for (let index = 0; index < oldFreqs.length - 1; index++) {
        if (frequency >= oldFreqs[index] && frequency <= oldFreqs[index + 1]) {
          const denom = Math.log10(oldFreqs[index + 1]) - Math.log10(oldFreqs[index]);
          const share = Number.isFinite(denom) && denom !== 0 ? (Math.log10(frequency) - Math.log10(oldFreqs[index])) / denom : 0;
          gainDb = oldGains[index] + share * (oldGains[index + 1] - oldGains[index]);
          break;
        }
      }
    }
    out.push(roundGain(gainDb));
  }
  return out;
}

/** Band frequencies for a band count (DSP_SPECIFICATION 8.1). */
export function bandFrequencies(count: number): number[] {
  const clamped = clampNumber(Math.round(count), MIN_BANDS, MAX_BANDS);
  const named = NAMED_BANDS[clamped];
  if (named) return [...named];
  return Array.from({ length: clamped }, (_, i) =>
    Math.round(EQ_MIN_HZ * Math.pow(EQ_MAX_HZ / EQ_MIN_HZ, i / (clamped - 1)) * 100) / 100);
}

/** The band count a user typed; null for an empty, unreadable or zero entry. */
export function typedBandCount(raw: string | number): number | null {
  return parseInt(String(raw), 10) || null;
}

/** The per-band parameters, which the backend only accepts with one common length. */
export interface EqBandLists {
  bandCount: number;
  frequencies: number[];
  gains: number[];
  slopes: number[];
  slopeManual: number[];
}

/** Band lists without any slope set by hand. */
export function listsFor(frequencies: number[], gains: number[]): EqBandLists {
  const none = new Array<number>(frequencies.length).fill(0);
  return { bandCount: frequencies.length, frequencies, gains, slopes: none, slopeManual: [...none] };
}

/** The current curve resampled to a new band count. */
export function bandLists(oldFreqs: number[], oldGains: number[], count: number): EqBandLists {
  const next = bandFrequencies(clampNumber(count, MIN_BANDS, MAX_BANDS));
  return listsFor(next, resampleGains(oldFreqs, oldGains, next));
}

/** A typed or dragged frequency kept inside the range and between its neighbours. */
export function clampBandFrequency(freqs: number[], index: number, wanted: number): number {
  const low = index > 0 ? Math.ceil((freqs[index - 1] + EQ_SPACING_HZ) * 100) / 100 : EQ_MIN_HZ;
  const high = index < freqs.length - 1 ? Math.floor((freqs[index + 1] - EQ_SPACING_HZ) * 100) / 100 : EQ_MAX_HZ;
  if (low > high) return freqs[index];
  return clampNumber(wanted, low, high);
}
