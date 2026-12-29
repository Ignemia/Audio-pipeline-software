// What the app says is heard, read once at the border.
import { AUDITION_MODES, type AuditionMode, type AuditionState } from '../types/pipeline.ts';
import { record } from './apiValues.ts';

/** The mode an answer names, else the fallback. */
export function auditionModeOf(value: unknown, fallback: AuditionMode): AuditionMode {
  return AUDITION_MODES.find((mode) => mode === value) ?? fallback;
}

/** What is heard; null when the answer names no nodes. */
export function readAudition(raw: unknown): AuditionState | null {
  const { mode, selected_node_ids: ids } = record(raw);
  return Array.isArray(ids) ? { mode: auditionModeOf(mode, 'output'), selected_node_ids: ids.map(String) } : null;
}
