// Pure gain rules of the equalizer popup (DSP_SPECIFICATION 8.1 and 8.3).
export type GainTag = 'HP' | 'LP' | 'CUT';

export const EQ_MAX_DB = 18;
const STEPS_PER_DB = 10;

/** Gain clamped to the EQ range and rounded to the drag step. */
export function snapGain(db: number): number {
  const clamped = Math.max(-EQ_MAX_DB, Math.min(EQ_MAX_DB, db));
  return Math.round(clamped * STEPS_PER_DB) / STEPS_PER_DB;
}

/** Label of a point that removes its band, or null. */
export function gainTag(gains: number[], index: number): GainTag | null {
  if (gains[index] > -EQ_MAX_DB) return null;
  if (index === 0) return 'HP';
  return index === gains.length - 1 ? 'LP' : 'CUT';
}
