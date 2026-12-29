// Places on a logarithmic scale: 0 at the lower end, 1 at the upper one.

/** Where a value stands between `min` and `max`. */
export function logRatio(value: number, min: number, max: number): number {
  return Math.log(value / min) / Math.log(max / min);
}

/** The value at a place of the scale. */
export function logValue(ratio: number, min: number, max: number): number {
  return min * Math.pow(max / min, ratio);
}
