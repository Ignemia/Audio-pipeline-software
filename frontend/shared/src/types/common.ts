export type PillTone = 'neutral' | 'ok' | 'warn' | 'danger' | 'accent';

export interface ApiEnvelope<T = Record<string, unknown>> {
  success: boolean;
  message?: string;
  error?: string;
  status?: string;
  data?: T;
  [key: string]: unknown;
}

export interface ClarificationItem {
  title: string;
  text: string;
  tip?: string;
}

export function clampNumber(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min;
  return Math.max(min, Math.min(max, value));
}
