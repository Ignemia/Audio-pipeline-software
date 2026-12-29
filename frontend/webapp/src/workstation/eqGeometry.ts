// Pure gain rules of the equalizer popup (DSP_SPECIFICATION 8.1 and 8.3).
import { EQ_MAX_DB } from '../constants/eqLimits.ts';
import { clampNumber } from '../../../shared/src/types/common.ts';

/** A mark for a band at the bottom of the plot. */
export type GainTag = 'HP' | 'LP' | 'CUT';

const STEPS_PER_DB = 10;
const GAIN_TAG_TITLES: Record<GainTag, string> = {
  HP: 'High-pass: everything below this band is removed',
  LP: 'Low-pass: everything above this band is removed',
  CUT: 'This band is removed',
};

/** Gain clamped to the EQ range and rounded to the drag step. */
export function snapGain(db: number): number {
  const clamped = clampNumber(db, -EQ_MAX_DB, EQ_MAX_DB);
  return Math.round(clamped * STEPS_PER_DB) / STEPS_PER_DB;
}

/** Label of a point that removes its band, or null. */
export function gainTag(gains: number[], index: number): GainTag | null {
  if (index < 0 || index >= gains.length || !(gains[index] <= -EQ_MAX_DB)) return null;
  if (index === 0) return 'HP';
  return index === gains.length - 1 ? 'LP' : 'CUT';
}

/** What the tag of a point means, in plain words; empty without a tag. */
export function gainTagTitle(gains: number[], index: number): string {
  const tag = gainTag(gains, index);
  return tag ? GAIN_TAG_TITLES[tag] : '';
}
