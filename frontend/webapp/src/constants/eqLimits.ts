// Limits of the equalizer. They repeat EqConstants of the backend, which has the last word.
export const EQ_MAX_DB = 18;
export const EQ_MIN_HZ = 20;
export const EQ_MAX_HZ = 20000;
export const MIN_BANDS = 3;
export const MAX_BANDS = 32;
export const DEFAULT_BANDS = 10;
/** Just above the smallest distance the backend accepts, 4.9 Hz (EQ-R13), so rounding cannot fall below it. */
export const EQ_SPACING_HZ = 4.91;

/** Fixed frequencies for the usual band counts (DSP_SPECIFICATION 8.1). */
export const NAMED_BANDS: Readonly<Record<number, readonly number[]>> = {
  7: [60, 150, 400, 1000, 2400, 6000, 15000],
  10: [31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
  15: [25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000],
};
/** The band counts with a quick button. */
export const BAND_COUNT_CHOICES: readonly number[] = Object.keys(NAMED_BANDS).map(Number);
