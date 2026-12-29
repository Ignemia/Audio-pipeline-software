// The words of the saved values of a node, as its graph card and Compare both write them.
// Pure: nothing live is read, so a saved take can only show what was saved.
import { num } from './apiValues.ts';
import { numberText } from './minusSign.ts';

/** The saved settings of one node. */
export type SavedValues = Record<string, unknown>;

// Short names of the speech detectors other than Silero, which has several ids.
const DETECTOR_NAMES: Record<string, string> = { heuristic: 'Heuristic', resonant_cnn: 'ResonantVAD' };

/** The name of a detector, or `other` for an id without one. */
export function detectorName(id: string, other: string): string {
  if (id.startsWith('silero')) return 'Silero';
  return DETECTOR_NAMES[id] ?? other;
}

/** Badge and mode words of the echo canceller: what it cancels. */
export function aecWords(saved: SavedValues): { badge: string; mode: string } {
  const loopOn = saved.cancelSpeakerLoop !== false;
  const revOn = Boolean(saved.dereverbEnabled);
  if (loopOn && revOn) return { badge: 'AEC+REV', mode: 'Loop + Room' };
  if (loopOn) return { badge: 'AEC', mode: 'Speaker Loop' };
  if (revOn) return { badge: 'DEREV', mode: 'Dereverb Only' };
  return { badge: 'IDLE', mode: 'Standby' };
}

/** A level or gain in dB. */
const decibels = (value: unknown, signed = false): string => numberText(num(value), { unit: 'dB', signed });

/** The gain of the output node, which older settings call trim, and its cap when it has one. */
function outputGainText({ gain, trim, outputCap }: SavedValues): string {
  const gainDb = typeof gain === 'number' ? gain : num(trim);
  const cap = typeof outputCap === 'number' && outputCap < 0 ? ` · Cap ${numberText(outputCap)}` : '';
  return `${decibels(gainDb, true)}${cap}`;
}

/** The text of each card row that words a saved value, by the id of the row. */
export const SAVED_ROW_TEXTS: Record<string, (saved: SavedValues) => string> = {
  'stat-input-trim': (saved) => decibels(saved.trim, true),
  'stat-ancin-trim': (saved) => decibels(saved.trim, true),
  'stat-anc-depth': (saved) => decibels(saved.depthDb),
  'stat-aec-mode': (saved) => aecWords(saved).mode,
  'stat-gate-thresh': (saved) => decibels(saved.thresh),
  'stat-gate-rel': (saved) => `${saved.release} ms`,
  'stat-sgate-backend': (saved) => detectorName(String(saved.backend), 'Silero'),
  'stat-sgate-lookahead': (saved) => `${num(saved.lookaheadMs, 120)} ms`,
  'stat-hpf-cutoff': (saved) => `${saved.cutoff} Hz`,
  'stat-hpf-slope': (saved) => String(saved.slope),
  'stat-comp-thresh': (saved) => decibels(saved.thresh),
  'stat-comp-makeup': (saved) => decibels(saved.makeup, true),
  'stat-lim-ceil': (saved) => numberText(num(saved.ceiling), { unit: 'dBFS' }),
  'stat-lim-rel': (saved) => `${saved.release} ms`,
  'stat-out-gain': outputGainText,
};
