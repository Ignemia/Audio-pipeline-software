// Presets of the whole pipeline: each one sets several nodes at once.
import type { NodeStateMap } from '../types/pipeline';
import { HpfUiConstants } from './hpfUiConstants.ts';
import { LimiterUiConstants } from './limiterUiConstants.ts';

export interface OverarchingPreset {
  label: string;
  summary: string;
  /** Voice preset of the equalizer; its curves live in the backend. */
  eqPreset: string | null;
  apply: ((nodeStates: NodeStateMap) => void) | null;
}

export const OVERARCHING_PRESETS = {
  close_balanced: {
    label: '🎙️ Mic Closer to Face · Balanced Room',
    summary: 'For a mic 5-10 cm from your mouth in a normal room. Takes away the boomy bass, quiets noise between sentences, removes background noise and keeps your voice at an even loudness.',
    eqPreset: 'balanced',
    /** Set the node values of this preset. */
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 85;
      nodeStates.hpf.slope = '18 dB/oct';
      nodeStates.hpf.qFactor = HpfUiConstants.NEUTRAL_Q;
      nodeStates.gate.thresh = -40;
      nodeStates.gate.closeThresh = -46;
      nodeStates.gate.floor = -75;
      nodeStates.denoise.limit = 28;
      nodeStates.denoise.preset = 'balanced';
      nodeStates.comp.thresh = -18;
      nodeStates.comp.ratio = 3.2;
      nodeStates.comp.makeup = 3.5;
      nodeStates.comp.whisperBoost = 5.0;
      nodeStates.comp.yellTame = 50;
      nodeStates.comp.targetVol = 0.0;
      nodeStates.limiter.ceiling = -1.0;
      nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST;
      nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS;
      nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS;
      nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  close_noisy: {
    label: '🔊 Mic Closer to Face · Noisy Room / Mechanical Keyboard',
    summary: 'For a close mic next to a loud keyboard, mouse or fan. Mutes harder between sentences, removes more noise and evens out your loudness more strongly.',
    eqPreset: 'balanced',
    /** Set the node values of this preset. */
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 90;
      nodeStates.hpf.slope = '18 dB/oct';
      nodeStates.hpf.qFactor = HpfUiConstants.NEUTRAL_Q;
      nodeStates.gate.thresh = -36;
      nodeStates.gate.closeThresh = -44;
      nodeStates.gate.floor = -85;
      nodeStates.denoise.limit = 35;
      nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -20;
      nodeStates.comp.ratio = 3.5;
      nodeStates.comp.makeup = 4.0;
      nodeStates.comp.whisperBoost = 5.5;
      nodeStates.comp.yellTame = 60;
      nodeStates.comp.targetVol = 0.0;
      nodeStates.limiter.ceiling = -1.0;
      nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST;
      nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS;
      nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS;
      nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  close_construction: {
    label: '🪟 Mic Closer to Face · Construction Behind Closed Window',
    summary: 'For drills or traffic behind a closed window. Removes much more noise, cuts deep rumble, mutes firmly between sentences and makes speech clearer.',
    eqPreset: 'clarity',
    /** Set the node values of this preset. */
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 100;
      nodeStates.hpf.slope = '24 dB/oct';
      nodeStates.hpf.qFactor = HpfUiConstants.NEUTRAL_Q;
      nodeStates.gate.thresh = -34;
      nodeStates.gate.closeThresh = -42;
      nodeStates.gate.floor = -90;
      nodeStates.denoise.limit = 44;
      nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -19;
      nodeStates.comp.ratio = 3.8;
      nodeStates.comp.makeup = 4.0;
      nodeStates.comp.whisperBoost = 6.0;
      nodeStates.comp.yellTame = 65;
      nodeStates.comp.targetVol = 0.0;
      nodeStates.limiter.ceiling = -1.0;
      nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST;
      nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS;
      nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS;
      nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  far_quiet: {
    label: '📏 Mic Further from Face (30–50 cm) · Quiet Room',
    summary: 'For a desk mic 30-50 cm away in a quiet room. Makes your voice louder, mutes gently, keeps its warmth and evens out the loudness.',
    eqPreset: 'radio',
    /** Set the node values of this preset. */
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.input.trim = 5.0;
      nodeStates.hpf.cutoff = 65;
      nodeStates.hpf.slope = '12 dB/oct';
      nodeStates.hpf.qFactor = HpfUiConstants.NEUTRAL_Q;
      nodeStates.gate.thresh = -48;
      nodeStates.gate.closeThresh = -54;
      nodeStates.gate.hold = 150;
      nodeStates.gate.release = 200;
      nodeStates.gate.floor = -40;
      nodeStates.gate.sidechainEnabled = true;
      nodeStates.gate.autoFloorMargin = true;
      nodeStates.denoise.limit = 22;
      nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -26;
      nodeStates.comp.ratio = 4.5;
      nodeStates.comp.makeup = 6.5;
      nodeStates.comp.whisperBoost = 8.0;
      nodeStates.comp.yellTame = 55;
      nodeStates.comp.targetVol = 0.0;
      nodeStates.limiter.ceiling = -0.5;
      nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH;
      nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS;
      nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS;
      nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
    }
  },
  far_noisy: {
    label: '🚗 Mic Further from Face (30–50 cm) · Noisy / Street Traffic',
    summary: 'For a desk mic further away with traffic or air conditioning. Makes your voice louder, removes much more noise and makes speech clearer.',
    eqPreset: 'clarity',
    /** Set the node values of this preset. */
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.input.trim = 4.5;
      nodeStates.hpf.cutoff = 85;
      nodeStates.hpf.slope = '18 dB/oct';
      nodeStates.hpf.qFactor = HpfUiConstants.NEUTRAL_Q;
      nodeStates.gate.thresh = -42;
      nodeStates.gate.closeThresh = -50;
      nodeStates.gate.floor = -80;
      nodeStates.denoise.limit = 40;
      nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -24;
      nodeStates.comp.ratio = 4.0;
      nodeStates.comp.makeup = 5.5;
      nodeStates.comp.whisperBoost = 7.5;
      nodeStates.comp.yellTame = 60;
      nodeStates.comp.targetVol = 0.0;
      nodeStates.limiter.ceiling = -0.5;
      nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH;
      nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS;
      nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS;
      nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
    }
  },
  broadcast_pro: {
    label: '📻 Pro Broadcast Studio · Warm & Crisp Dynamic Control',
    summary: 'A radio studio sound: warm and clear, with an even loudness and no harsh peaks when you get loud.',
    eqPreset: 'radio',
    /** Set the node values of this preset. */
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 75;
      nodeStates.hpf.slope = '12 dB/oct';
      nodeStates.hpf.qFactor = HpfUiConstants.NEUTRAL_Q;
      nodeStates.gate.thresh = -44;
      nodeStates.gate.closeThresh = -50;
      nodeStates.gate.floor = -70;
      nodeStates.denoise.limit = 24;
      nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -22;
      nodeStates.comp.ratio = 4.0;
      nodeStates.comp.makeup = 5.0;
      nodeStates.comp.knee = 8.0;
      nodeStates.comp.whisperBoost = 6.5;
      nodeStates.comp.yellTame = 55;
      nodeStates.comp.targetVol = 0.0;
      nodeStates.limiter.ceiling = -0.5;
      nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH;
      nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS;
      nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS;
      nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  custom: {
    label: '✨ Custom (Per-Node Tweaked)',
    summary: 'You changed single filters yourself. Choose a setup above to replace their settings.',
    eqPreset: null,
    apply: null
  }
} satisfies Record<string, OverarchingPreset>;

export type OverarchingPresetId = keyof typeof OVERARCHING_PRESETS;

/** No preset: the nodes were set one by one. */
export const CUSTOM_PRESET_ID: OverarchingPresetId = 'custom';

/** True when the value names a preset. */
export function isOverarchingPresetId(value: unknown): value is OverarchingPresetId {
  return typeof value === 'string' && Object.prototype.hasOwnProperty.call(OVERARCHING_PRESETS, value);
}
