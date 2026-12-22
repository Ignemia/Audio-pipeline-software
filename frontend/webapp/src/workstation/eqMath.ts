// Port of the legacy EQ band helpers (log frequency grid, Hz formatting/parsing, gain resampling).
export function generateLogFrequencies(count: number): number[] {
  const minF = 31.25;
  const maxF = 16000;
  const freqs: number[] = [];
  for (let i = 0; i < count; i++) {
    const ratio = count <= 1 ? 0 : i / (count - 1);
    const rawF = minF * Math.pow(maxF / minF, ratio);
    let rounded: number;
    if (rawF < 100) rounded = Math.round(rawF);
    else if (rawF < 1000) rounded = Math.round(rawF / 5) * 5;
    else if (rawF < 10000) rounded = Math.round(rawF / 50) * 50;
    else rounded = Math.round(rawF / 100) * 100;
    freqs.push(rounded);
  }
  return freqs;
}

export function formatHz(hz: number): string {
  if (hz >= 1000) {
    const k = hz / 1000;
    return (k % 1 === 0 ? k.toFixed(0) : k.toFixed(1)) + 'k';
  }
  return Math.round(hz).toString();
}

export function parseHz(input: string | number): number {
  if (typeof input === 'number') return Math.max(20, Math.min(20000, Math.round(input)));
  const str = String(input).trim().toLowerCase();
  const mult = str.includes('k') ? 1000 : 1;
  let val = parseFloat(str.replace(/[^\d.]/g, '')) * mult;
  if (isNaN(val) || val <= 0) val = 1000;
  return Math.max(20, Math.min(20000, Math.round(val)));
}

export function resampleGains(oldFreqs: number[], oldGains: number[], newFreqs: number[]): number[] {
  const out: number[] = [];
  for (const f of newFreqs) {
    let g = 0;
    if (f <= oldFreqs[0]) g = oldGains[0];
    else if (f >= oldFreqs[oldFreqs.length - 1]) g = oldGains[oldFreqs.length - 1];
    else {
      for (let j = 0; j < oldFreqs.length - 1; j++) {
        if (f >= oldFreqs[j] && f <= oldFreqs[j + 1]) {
          const t = (Math.log10(f) - Math.log10(oldFreqs[j])) / (Math.log10(oldFreqs[j + 1]) - Math.log10(oldFreqs[j]));
          g = oldGains[j] + t * (oldGains[j + 1] - oldGains[j]);
          break;
        }
      }
    }
    out.push(Math.round(g * 10) / 10);
  }
  return out;
}

const NAMED_BANDS: Record<number, number[]> = {
  7: [60, 150, 400, 1000, 2400, 6000, 15000],
  10: [31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
  15: [25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000],
};

/** Band frequencies for a band count (DSP_SPECIFICATION 8.1). */
export function bandFrequencies(count: number): number[] {
  const named = NAMED_BANDS[count];
  if (named) return [...named];
  return Array.from({ length: count }, (_, i) => Math.round(20 * Math.pow(1000, i / (count - 1)) * 100) / 100);
}

const MIN_BANDS = 3;
const MAX_BANDS = 32;
const SPACING_HZ = 4.91; // just above the backend minimum of 4.9 Hz (EQ-R13)

/** The per-band parameters, which the backend only accepts with one common length. */
export interface EqBandLists {
  bandCount: number;
  frequencies: number[];
  gains: number[];
  slopes: number[];
  slopeManual: number[];
}

function listsFor(frequencies: number[], gains: number[]): EqBandLists {
  const none = new Array<number>(frequencies.length).fill(0);
  return { bandCount: frequencies.length, frequencies, gains, slopes: none, slopeManual: [...none] };
}

/** The current curve resampled to a new band count. */
export function bandLists(oldFreqs: number[], oldGains: number[], count: number): EqBandLists {
  const next = bandFrequencies(Math.max(MIN_BANDS, Math.min(MAX_BANDS, count)));
  return listsFor(next, resampleGains(oldFreqs, oldGains, next));
}

/** A ten-band preset curve at the current band count. */
export function presetLists(presetGains: number[], count: number): EqBandLists {
  const reference = bandFrequencies(presetGains.length);
  if (count === presetGains.length) return listsFor(reference, [...presetGains]);
  return bandLists(reference, presetGains, count);
}

/** A typed or dragged frequency kept inside the range and between its neighbours. */
export function clampBandFrequency(freqs: number[], index: number, wanted: number): number {
  const low = index > 0 ? Math.ceil((freqs[index - 1] + SPACING_HZ) * 100) / 100 : 20;
  const high = index < freqs.length - 1 ? Math.floor((freqs[index + 1] - SPACING_HZ) * 100) / 100 : 20000;
  if (low > high) return freqs[index];
  return Math.max(low, Math.min(high, wanted));
}
