// Pure gain rules of the equalizer popup (M14 skeleton).
export type GainTag = 'HP' | 'LP' | 'CUT';

/** Gain clamped to the EQ range and rounded to the drag step. */
export function snapGain(_db: number): number {
  return Number.NaN;
}

/** Label of a point that removes its band, or null. */
export function gainTag(_gains: number[], _index: number): GainTag | null {
  return null;
}
