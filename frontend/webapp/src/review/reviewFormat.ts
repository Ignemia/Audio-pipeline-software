// Texts of the Compare view.
import { APP_SAMPLE_RATE } from '../constants/audioConstants.ts';
import type { RecordingTake } from '../types/review.ts';

const MS_PER_DAY = 86_400_000;

/** Minutes, seconds and hundredths, such as 0:04.84. */
export function formatTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return '0:00.00';
  const hundredths = Math.round(sec * 100);
  const rest = (hundredths % 6000) / 100;
  return `${Math.floor(hundredths / 6000)}:${rest < 10 ? '0' : ''}${rest.toFixed(2)}`;
}

/** "Today 13:42", "Yesterday 19:05" or the date and time. */
export function formatCreated(iso: string | undefined, now: Date = new Date()): string {
  const createdAt = new Date(iso ?? '');
  if (Number.isNaN(createdAt.getTime())) return '';
  /** The calendar day of a date, without its time. */
  const day = (date: Date): number => Date.UTC(date.getFullYear(), date.getMonth(), date.getDate());
  const age = (day(now) - day(createdAt)) / MS_PER_DAY;
  const time = createdAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  if (age === 0) return `Today ${time}`;
  return age === 1 ? `Yesterday ${time}` : `${createdAt.toLocaleDateString()} ${time}`;
}

/** "48 kHz" or "44.1 kHz"; takes without a saved rate were recorded at 48 kHz. */
export function formatSampleRate(hz: number | undefined): string {
  return `${Number(hz || APP_SAMPLE_RATE) / 1000} kHz`;
}

/** The microphone a take was made with; empty when it is not known. */
export function micNameOf(take: RecordingTake): string {
  const dev = take.node_params_snapshot?.input?.params?.dev;
  return take.input_device_name || (typeof dev === 'string' ? dev : '');
}

/** True for a take made in the test environment. */
export const isTestTake = (take: RecordingTake): boolean => take.environment_mode === 'implemented_only';
