// Presets of the whole pipeline: each one sets several nodes at once.
import { reactionTiming } from '../workstation/limiterReaction.ts';
import type { LimiterReactionMode } from '../types/nodeChoices.ts';
import { CompressorUiConstants } from './compressorUiConstants.ts';
import type { DenoisePresetId } from './denoiseConstants.ts';
import { HpfUiConstants, type HpfSlope } from './hpfUiConstants.ts';
import { LimiterUiConstants } from './limiterUiConstants.ts';

/** The values a preset sets. Every preset sets all of them, so none depends on the one before it. */
export interface OverarchingValues {
  input: { trim: number };
  hpf: { cutoff: number; slope: HpfSlope; qFactor: number };
  gate: {
    thresh: number;
    closeThresh: number;
    hold: number;
    release: number;
    floor: number;
    sidechainEnabled: boolean;
    autoFloorMargin: boolean;
  };
  denoise: { limit: number; preset: DenoisePresetId | 'custom' };
  comp: {
    thresh: number;
    ratio: number;
    makeup: number;
    knee: number;
    whisperBoost: number;
    yellTame: number;
    targetVol: number;
  };
  limiter: { ceiling: number; reactionMode: LimiterReactionMode; release: number; lookahead: number; holdMs: number };
}

export interface OverarchingPreset {
  label: string;
  summary: string;
  /** Voice preset of the equalizer; its curves live in the backend. */
  eqPreset: string | null;
  values: OverarchingValues | null;
}

// The gate values that are the same in every preset: the factory settings.
const GATE_BASICS = { hold: 150, release: 200, sidechainEnabled: true, autoFloorMargin: true };
const KNEE_DB = CompressorUiConstants.DEFAULT_KNEE_DB;
const FAST_LIMITER = { reactionMode: LimiterUiConstants.REACTION_FAST, ...reactionTiming(LimiterUiConstants.REACTION_FAST) };
const SMOOTH_LIMITER = { reactionMode: LimiterUiConstants.REACTION_SMOOTH, ...reactionTiming(LimiterUiConstants.REACTION_SMOOTH) };

export const OVERARCHING_PRESETS = {
  close_balanced: {
    label: '🎙️ Mic Closer to Face · Balanced Room',
    summary: 'For a mic 5-10 cm from your mouth in a normal room. Takes away the boomy bass, quiets noise between sentences, removes background noise and keeps your voice at an even loudness.',
    eqPreset: 'balanced',
    values: {
      input: { trim: 0.0 },
      hpf: { cutoff: 85, slope: '18 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q },
      gate: { ...GATE_BASICS, thresh: -40, closeThresh: -46, floor: -75 },
      denoise: { limit: 28, preset: 'balanced' },
      comp: { thresh: -18, ratio: 3.2, makeup: 3.5, knee: KNEE_DB, whisperBoost: 4.0, yellTame: 50, targetVol: 0.0 },
      limiter: { ...FAST_LIMITER, ceiling: -1.0 },
    },
  },
  close_noisy: {
    label: '🔊 Mic Closer to Face · Noisy Room / Mechanical Keyboard',
    summary: 'For a close mic next to a loud keyboard, mouse or fan. Mutes harder between sentences, removes more noise and evens out your loudness more strongly.',
    eqPreset: 'balanced',
    values: {
      input: { trim: 0.0 },
      hpf: { cutoff: 90, slope: '18 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q },
      gate: { ...GATE_BASICS, thresh: -36, closeThresh: -44, floor: -85 },
      denoise: { limit: 35, preset: 'custom' },
      comp: { thresh: -20, ratio: 3.5, makeup: 4.0, knee: KNEE_DB, whisperBoost: 2.0, yellTame: 60, targetVol: 0.0 },
      limiter: { ...FAST_LIMITER, ceiling: -1.0 },
    },
  },
  close_construction: {
    label: '🪟 Mic Closer to Face · Construction Behind Closed Window',
    summary: 'For drills or traffic behind a closed window. Removes much more noise, cuts deep rumble, mutes firmly between sentences and makes speech clearer.',
    eqPreset: 'clarity',
    values: {
      input: { trim: 0.0 },
      hpf: { cutoff: 100, slope: '24 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q },
      gate: { ...GATE_BASICS, thresh: -34, closeThresh: -42, floor: -90 },
      denoise: { limit: 44, preset: 'custom' },
      comp: { thresh: -19, ratio: 3.8, makeup: 4.0, knee: KNEE_DB, whisperBoost: 0.0, yellTame: 65, targetVol: 0.0 },
      limiter: { ...FAST_LIMITER, ceiling: -1.5 },
    },
  },
  far_quiet: {
    label: '📏 Mic Further from Face (30–50 cm) · Quiet Room',
    summary: 'For a desk mic 30-50 cm away in a quiet room. Makes your voice louder, mutes gently, keeps its warmth and evens out the loudness.',
    eqPreset: 'radio',
    values: {
      input: { trim: 5.0 },
      hpf: { cutoff: 65, slope: '12 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q },
      gate: { ...GATE_BASICS, thresh: -48, closeThresh: -54, floor: -40 },
      denoise: { limit: 22, preset: 'custom' },
      comp: { thresh: -26, ratio: 4.5, makeup: 6.5, knee: KNEE_DB, whisperBoost: 5.5, yellTame: 55, targetVol: 0.0 },
      limiter: { ...SMOOTH_LIMITER, ceiling: -1.0 },
    },
  },
  far_noisy: {
    label: '🚗 Mic Further from Face (30–50 cm) · Noisy / Street Traffic',
    summary: 'For a desk mic further away with traffic or air conditioning. Makes your voice louder, removes much more noise and makes speech clearer.',
    eqPreset: 'clarity',
    values: {
      input: { trim: 4.5 },
      hpf: { cutoff: 85, slope: '18 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q },
      gate: { ...GATE_BASICS, thresh: -42, closeThresh: -50, floor: -80 },
      denoise: { limit: 40, preset: 'custom' },
      comp: { thresh: -24, ratio: 4.0, makeup: 5.5, knee: KNEE_DB, whisperBoost: 1.5, yellTame: 60, targetVol: 0.0 },
      limiter: { ...SMOOTH_LIMITER, ceiling: -1.5 },
    },
  },
  broadcast_pro: {
    label: '📻 Pro Broadcast Studio · Warm & Crisp Dynamic Control',
    summary: 'A radio studio sound: warm and clear, with an even loudness and no harsh peaks when you get loud.',
    eqPreset: 'radio',
    values: {
      input: { trim: 0.0 },
      hpf: { cutoff: 75, slope: '12 dB/oct', qFactor: HpfUiConstants.NEUTRAL_Q },
      gate: { ...GATE_BASICS, thresh: -44, closeThresh: -50, floor: -70 },
      denoise: { limit: 24, preset: 'custom' },
      comp: { thresh: -22, ratio: 4.0, makeup: 5.0, knee: 8.0, whisperBoost: 4.0, yellTame: 55, targetVol: 0.0 },
      limiter: { ...SMOOTH_LIMITER, ceiling: -1.0 },
    },
  },
  custom: {
    label: '✨ Custom (Per-Node Tweaked)',
    summary: 'You changed single filters yourself. Choose a setup above to replace their settings.',
    eqPreset: null,
    values: null
  }
} satisfies Record<string, OverarchingPreset>;

export type OverarchingPresetId = keyof typeof OVERARCHING_PRESETS;

/** No preset: the nodes were set one by one. */
export const CUSTOM_PRESET_ID: OverarchingPresetId = 'custom';

/** True when the value names a preset. */
export function isOverarchingPresetId(value: unknown): value is OverarchingPresetId {
  return typeof value === 'string' && Object.prototype.hasOwnProperty.call(OVERARCHING_PRESETS, value);
}
