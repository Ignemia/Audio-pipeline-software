// The words of the saved values of a node, as its graph card and Compare both write them.
// Pure: nothing live is read, so a saved take can only show what was saved.
import { createDefaultNodeStates } from '../constants/pipelineDefaults.ts';
import type { VadBackendId } from '../types/pipeline.ts';
import { num } from './apiValues.ts';
import { CompressorMacroUiMapper } from './compressorMacroUiMapper.ts';
import { numberText } from './minusSign.ts';

/** The saved settings of one node. */
export type SavedValues = Record<string, unknown>;

/** The short names of the speech detectors. */
export const DETECTOR_NAMES: Record<VadBackendId, string> = { silero_onnx: 'Silero', heuristic: 'Heuristic' };

/** The name of a detector; an id without one is shown as it is. */
export function detectorName(id: string): string {
  return DETECTOR_NAMES[id as VadBackendId] ?? id;
}

/** Badge and mode words of the echo canceller: what it cancels. */
export function aecWords(saved: SavedValues): { badge: string; mode: string } {
  const loopOn = saved.cancelSpeakerLoop !== false;
  const revOn = Boolean(saved.dereverbEnabled);
  if (loopOn && revOn) return { badge: 'ECHO+ROOM', mode: 'Echo + Room' };
  if (loopOn) return { badge: 'ECHO', mode: 'Echo Cancelling' };
  if (revOn) return { badge: 'ROOM', mode: 'Dereverb Only' };
  return { badge: 'IDLE', mode: 'Standby' };
}

const SPEECH_GATE_DEFAULTS = createDefaultNodeStates().speech_gate;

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
  'ra-stat-input-trim': (saved) => decibels(saved.trim, true),
  'ra-stat-ancin-trim': (saved) => decibels(saved.trim, true),
  'ra-stat-anc-depth': (saved) => decibels(saved.depthDb),
  'ra-stat-aec-mode': (saved) => aecWords(saved).mode,
  'ra-stat-gate-thresh': (saved) => decibels(saved.thresh),
  'ra-stat-gate-rel': (saved) => `${saved.release} ms`,
  'ra-stat-sgate-backend': (saved) => detectorName(String(saved.backend ?? SPEECH_GATE_DEFAULTS.backend)),
  'ra-stat-sgate-lookahead': (saved) => `${num(saved.lookaheadMs, num(SPEECH_GATE_DEFAULTS.lookaheadMs))} ms`,
  'ra-stat-hpf-cutoff': (saved) => `${saved.cutoff} Hz`,
  'ra-stat-hpf-slope': (saved) => String(saved.slope),
  'ra-stat-comp-thresh': (saved) => decibels(CompressorMacroUiMapper.running(saved).thresh),
  'ra-stat-comp-makeup': (saved) => decibels(CompressorMacroUiMapper.running(saved).makeup, true),
  'ra-stat-lim-ceil': (saved) => numberText(num(saved.ceiling), { unit: 'dBFS' }),
  'ra-stat-lim-rel': (saved) => `${saved.release} ms`,
  'ra-stat-out-gain': outputGainText,
};
