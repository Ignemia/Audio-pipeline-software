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

export function clampBandFrequency(freqs: number[], index: number, parsed: number): number {
  const n = freqs.length;
  let fMin = index > 0 ? Math.round(freqs[index - 1] * 1.05 + 1) : 20;
  let fMax = index < n - 1 ? Math.round(freqs[index + 1] * 0.95 - 1) : 20000;
  if (fMin >= fMax) {
    fMin = index > 0 ? freqs[index - 1] + 1 : 20;
    fMax = index < n - 1 ? freqs[index + 1] - 1 : 20000;
    if (fMin >= fMax) fMin = fMax;
  }
  return Math.max(fMin, Math.min(fMax, parsed));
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
