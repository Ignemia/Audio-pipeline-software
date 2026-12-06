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

export function formatDb(value: number, digits = 1): string {
  if (!Number.isFinite(value)) return '0.0 dB';
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(digits)} dB`;
}

export function formatHz(hz: number): string {
  if (!Number.isFinite(hz)) return '0 Hz';
  if (hz >= 1000) {
    const khz = hz / 1000;
    return Number.isInteger(khz) ? `${khz}k` : `${khz.toFixed(1)}k`;
  }
  return `${Math.round(hz)}`;
}

export function parseHz(input: string): number {
  const clean = input.trim().toLowerCase().replace(/hz/g, '');
  if (clean.endsWith('k')) {
    return parseFloat(clean.slice(0, -1)) * 1000;
  }
  return parseFloat(clean);
}
