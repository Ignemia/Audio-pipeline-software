// Voice presets of the equalizer (M-14 task 14-002): names, labels and tolerances of the preset bar.
import { EqCurveTypes, type EqCurveType } from './eqCurveTypes.ts';

/** How high the voice is that a preset curve is made for. */
export type VoicePitch = 'low' | 'general' | 'high';

export const EQ_PRESETS_PATH = '/api/eq/presets';

/** Order of the pitch button. */
export const PITCH_ORDER: readonly VoicePitch[] = ['low', 'general', 'high'];
/** A preset starts on the first of these it has: General, or Very high for the extreme voices. */
export const DEFAULT_PITCH_ORDER: readonly VoicePitch[] = ['general', 'high', 'low'];
export const PITCH_LABELS: Record<VoicePitch, string> = { low: 'Low', general: 'General', high: 'High' };
export const EXTREME_PRESET_ID = 'extreme';
export const EXTREME_PITCH_LABELS: Record<VoicePitch, string> = { low: 'Very deep', general: 'General', high: 'Very high' };

export const FLAT_PRESET_ID = 'flat';
/** `active_preset` is `<id>`, `<id>:<pitch>` or `own:<id>`; empty means Custom. */
export const PRESET_KEY_SEPARATOR = ':';
export const OWN_PRESET_PREFIX = 'own';
/** The curve type of every built-in preset. */
export const BUILTIN_CURVE_TYPE: EqCurveType = EqCurveTypes.PCHIP;
export const PRESET_NAME_MAX = 40;

// A curve still counts as the loaded preset when it differs by less than this (rounding on the way).
export const PRESET_MATCH_TOLERANCE_DB = 0.05;
export const PRESET_MATCH_TOLERANCE_HZ = 0.05;

export const PRESET_TEXT = {
  custom: 'Custom',
  ownCard: 'My preset',
  pitchLabel: 'Pitch configuration',
  pitchHint: 'Pick what fits your own voice. It adapts the preset and does not change your pitch.',
  builtinGroup: 'Built-in',
  ownGroup: 'My presets',
  loading: 'Loading presets…',
  unavailable: 'Not available',
  retry: 'Try again',
  offline: 'Presets need the running app.',
  loadFailed: 'Presets could not be loaded',
  requestFailed: 'The app did not answer.',
  badReply: 'The app sent a preset list that cannot be read.',
  notSent: 'Not saved yet. Please try again.',
  hiddenActive: 'Hidden from the list. It stays loaded.',
  hiddenCount: 'Hidden',
  showHidden: 'Show a hidden preset again',
  chainLoadFailed: 'The equalizer kept its curve: the voice presets could not be loaded.',
} as const;
