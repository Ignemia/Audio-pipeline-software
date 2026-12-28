// Pure rules of the equalizer voice presets: keys, list, pitch, loading and the step to Custom.
import { watchEffect } from 'vue';
import {
  BUILTIN_CURVE_TYPE, DEFAULT_PITCH_ORDER, EXTREME_PITCH_LABELS, EXTREME_PRESET_ID, OWN_PRESET_PREFIX, PITCH_LABELS,
  PITCH_ORDER, PRESET_KEY_SEPARATOR, PRESET_MATCH_TOLERANCE_DB, PRESET_MATCH_TOLERANCE_HZ, type VoicePitch, PRESET_TEXT } from '../constants/eqPresetConstants.ts';
import { DEFAULT_CURVE_TYPE, isEqCurveType, type EqCurveType } from '../constants/eqCurveTypes.ts';
import type { NodeBaseState } from '../types/pipeline.ts';
import { bandFrequencies, type EqBandLists } from './eqMath.ts';

/** The bands of a preset with the shape of its curve. */
export interface EqPresetCurve extends EqBandLists { curveType: EqCurveType }

/** A preset that comes with the app. */
export interface EqBuiltinPreset {
  id: string;
  title: string;
  note: string;
  hidden: boolean;
  curves: Partial<Record<VoicePitch, number[]>>;
}

/** A preset the user saved. */
export interface EqOwnPreset { id: string; title: string; hidden: boolean; curve: EqPresetCurve }

/** All presets for the band frequencies in use. */
export interface EqPresetLibrary { frequencies: number[]; presets: EqBuiltinPreset[]; own: EqOwnPreset[] }

/** A preset picked from the list, as its parts. */
export interface PresetKey { own: boolean; id: string; pitch: VoicePitch | null }

/** What the bar shows about the active preset. */
export interface ActivePreset {
  own: boolean;
  id: string;
  title: string;
  note: string;
  hidden: boolean;
  pitches: VoicePitch[];
  pitch: VoicePitch | null;
}

/** One entry of the preset list. */
export interface PresetOptionItem { value: string; title: string }

/** The preset list: built-in ones and the user's own. */
export interface PresetOptions { builtins: PresetOptionItem[]; own: PresetOptionItem[] }

/** An own preset the user hid. */
export interface HiddenPreset { id: string; title: string }

/** True for a known pitch name. */
const isPitch = (value: string): value is VoicePitch => (PITCH_ORDER as readonly string[]).includes(value);

/** Reads `active_preset`; null for Custom and for anything that is not a preset key. */
export function parsePresetKey(key: unknown): PresetKey | null {
  if (typeof key !== 'string' || !key) return null;
  const [head, tail, extra] = key.split(PRESET_KEY_SEPARATOR);
  if (!head || extra !== undefined) return null;
  if (tail === undefined) return head === OWN_PRESET_PREFIX ? null : { own: false, id: head, pitch: null };
  if (head === OWN_PRESET_PREFIX) return tail ? { own: true, id: tail, pitch: null } : null;
  return isPitch(tail) ? { own: false, id: head, pitch: tail } : null;
}

/** The key of one of the user's own presets. */
export const ownKey = (id: string): string => `${OWN_PRESET_PREFIX}${PRESET_KEY_SEPARATOR}${id}`;

/** The pitches a preset has, in button order. */
export function pitchesOf(preset: EqBuiltinPreset): VoicePitch[] {
  return PITCH_ORDER.filter((pitch) => preset.curves[pitch] !== undefined);
}

/** The chosen pitch when the preset has it, else its own start pitch. */
export function pitchFor(preset: EqBuiltinPreset, chosen: VoicePitch | null): VoicePitch | null {
  if (chosen && preset.curves[chosen]) return chosen;
  return DEFAULT_PITCH_ORDER.find((pitch) => preset.curves[pitch] !== undefined) ?? null;
}

/** The text of a pitch button; the extreme voices have their own words. */
export function pitchLabel(presetId: string, pitch: VoicePitch): string {
  return (presetId === EXTREME_PRESET_ID ? EXTREME_PITCH_LABELS : PITCH_LABELS)[pitch];
}

/** The key of a built-in preset with a pitch. */
export const pitchKey = (id: string, pitch: VoicePitch): string => `${id}${PRESET_KEY_SEPARATOR}${pitch}`;

/** The key of a built-in preset: only one with several curves names its pitch. */
export function builtinKey(preset: EqBuiltinPreset, chosen: VoicePitch | null): string {
  const pitch = pitchFor(preset, chosen);
  return pitchesOf(preset).length > 1 && pitch ? pitchKey(preset.id, pitch) : preset.id;
}

/** The key for an entry of the select list, or null for an unknown one. */
export function keyForOption(library: EqPresetLibrary, value: string, chosen: VoicePitch | null): string | null {
  const parsed = parsePresetKey(value);
  if (!parsed) return null;
  if (parsed.own) return library.own.some((one) => one.id === parsed.id) ? value : null;
  const preset = library.presets.find((one) => one.id === parsed.id);
  return preset ? builtinKey(preset, chosen) : null;
}

/** A short name of the saved preset for the graph card, which has no library at hand. */
export function eqPresetName(key: unknown): string {
  const parsed = parsePresetKey(key);
  if (!parsed) return PRESET_TEXT.custom;
  if (parsed.own) return PRESET_TEXT.ownCard;
  const words = parsed.id.replace(/_/g, ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** The preset a key names, or null when the library has no such curve. */
export function activePreset(library: EqPresetLibrary, key: unknown): ActivePreset | null {
  const parsed = parsePresetKey(key);
  if (!parsed) return null;
  if (parsed.own) {
    const own = library.own.find((one) => one.id === parsed.id);
    return own ? { own: true, id: own.id, title: own.title, note: '', hidden: own.hidden, pitches: [], pitch: null } : null;
  }
  const preset = library.presets.find((one) => one.id === parsed.id);
  if (!preset) return null;
  const pitches = pitchesOf(preset);
  const named = pitches.length > 1;
  // A preset with pitches needs one in its key, a one-curve preset must not have one.
  if (named !== (parsed.pitch !== null) || (parsed.pitch && !preset.curves[parsed.pitch])) return null;
  const { id, title, note, hidden } = preset;
  return { own: false, id, title, note, hidden, pitches: named ? pitches : [], pitch: parsed.pitch };
}

/** The complete curve of a built-in preset, which stores only its gains. */
function curveOfBuiltin(frequencies: number[], gains: number[]): EqPresetCurve {
  const none = new Array<number>(frequencies.length).fill(0);
  return {
    bandCount: frequencies.length, frequencies: [...frequencies], gains: [...gains], slopes: none, slopeManual: [...none],
    curveType: BUILTIN_CURVE_TYPE,
  };
}

/** A copy of the curve a key names, or null when the library has none. */
export function curveOfKey(library: EqPresetLibrary, key: unknown): EqPresetCurve | null {
  const active = activePreset(library, key);
  if (!active) return null;
  if (active.own) {
    const curve = library.own.find((one) => one.id === active.id)!.curve;
    return {
      ...curve, frequencies: [...curve.frequencies], gains: [...curve.gains], slopes: [...curve.slopes],
      slopeManual: [...curve.slopeManual],
    };
  }
  const preset = library.presets.find((one) => one.id === active.id)!;
  const gains = preset.curves[active.pitch ?? pitchFor(preset, null)!]!;
  return curveOfBuiltin(library.frequencies, gains);
}

/** The select list: everything not hidden, and always the active preset. */
export function presetOptions(library: EqPresetLibrary, key: unknown): PresetOptions {
  const active = activePreset(library, key);
  /** Filter for one kind of preset: visible, or the active one. */
  const listed = (own: boolean) => (one: { id: string; hidden: boolean }): boolean =>
    !one.hidden || (active !== null && active.own === own && active.id === one.id);
  return {
    builtins: library.presets.filter(listed(false)).map((one) => ({ value: one.id, title: one.title })),
    own: library.own.filter(listed(true)).map((one) => ({ value: ownKey(one.id), title: one.title })),
  };
}

/** Every hidden preset, built-in ones first. */
export function hiddenPresets(library: EqPresetLibrary): HiddenPreset[] {
  return [...library.presets, ...library.own].filter((one) => one.hidden).map(({ id, title }) => ({ id, title }));
}

/** The curve the equalizer state holds now, every list of one length. */
export function curveFromState(state: NodeBaseState): EqPresetCurve {
  /** The value as a list; empty when it is none. */
  const numbers = (value: unknown): number[] => (Array.isArray(value) ? (value as number[]) : []);
  const gains = numbers(state.gains);
  const count = Number(state.bandCount) || gains.length;
  const frequencies = numbers(state.frequencies);
  /** One number per band, 0 where one is missing. */
  const perBand = (values: number[]): number[] => Array.from({ length: count }, (_, i) => Number(values[i]) || 0);
  return {
    bandCount: count,
    frequencies: frequencies.length === count ? [...frequencies] : bandFrequencies(count),
    gains: perBand(gains),
    slopes: perBand(numbers(state.slopes)),
    slopeManual: perBand(numbers(state.slopeManual)),
    curveType: isEqCurveType(state.curveType) ? state.curveType : DEFAULT_CURVE_TYPE,
  };
}

/** True when both curves sound the same. A slope only counts where it was set by hand. */
export function sameCurve(one: EqPresetCurve, other: EqPresetCurve): boolean {
  if (one.bandCount !== other.bandCount || one.curveType !== other.curveType) return false;
  /** Equal within the tolerance. */
  const near = (first: number, second: number, tolerance: number): boolean =>
    Math.abs(first - second) <= tolerance;
  return one.frequencies.every((hz, i) => near(hz, other.frequencies[i], PRESET_MATCH_TOLERANCE_HZ))
    && one.gains.every((db, i) => near(db, other.gains[i], PRESET_MATCH_TOLERANCE_DB))
    && one.slopeManual.every((flag, i) => Boolean(flag) === Boolean(other.slopeManual[i])
      && (!flag || near(one.slopes[i], other.slopes[i], PRESET_MATCH_TOLERANCE_DB)));
}

/** Put a preset into the equalizer state. Output gain and the locks stay. */
export function loadPreset(state: NodeBaseState, library: EqPresetLibrary, key: string): boolean {
  const curve = curveOfKey(library, key);
  if (!curve) return false;
  Object.assign(state, curve);
  state._activePreset = key; // last: the guard may have dropped the old key while the curve was changing
  return true;
}

/** Set Custom when the state no longer holds its preset's curve; true when it did so. */
export function settleActivePreset(state: NodeBaseState, library: EqPresetLibrary): boolean {
  if (!state._activePreset) return false;
  const curve = curveOfKey(library, state._activePreset);
  if (curve && sameCurve(curveFromState(state), curve)) return false;
  state._activePreset = null;
  return true;
}

/** The equalizer and the library a preset action works on. */
export interface GuardedPreset { state: NodeBaseState; library: EqPresetLibrary }

/**
 * Watch the edited equalizer and select Custom the moment its curve leaves the preset, whichever
 * control changed it. Synchronous, so the update sent for that change already says Custom.
 */
export function guardActivePreset(current: () => GuardedPreset | null): () => void {
  return watchEffect(() => {
    const now = current();
    if (now) settleActivePreset(now.state, now.library);
  }, { flush: 'sync' });
}
