/** The colour of a pill badge. */
export type PillTone = 'neutral' | 'ok' | 'warn' | 'danger' | 'accent';

/** The wrapping of every answer of the app. */
export interface ApiEnvelope<T = Record<string, unknown>> {
  success: boolean;
  message?: string;
  error?: string;
  status?: string;
  data?: T;
  [key: string]: unknown;
}

/** The value kept between the two limits; the lower one for a value that is no number. */
export function clampNumber(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min;
  return Math.max(min, Math.min(max, value));
}
