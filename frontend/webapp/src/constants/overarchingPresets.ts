// Overarching pipeline presets: verbatim port of design/mockup_legacy/mockup.js overarchingPresets.
import type { NodeStateMap } from '../types/pipeline';
import { LimiterUiConstants } from './dspUiConstants';

export interface OverarchingPreset {
  label: string;
  summary: string;
  apply: ((nodeStates: NodeStateMap) => void) | null;
}

export const OVERARCHING_PRESETS: Record<string, OverarchingPreset> = {
  close_balanced: {
    label: 'Mic Close · Balanced',
    summary: 'Tuned for microphones 5–10 cm from mouth. Rolls off low proximity boom (85 Hz HPF & -6 dB @ 250 Hz mud scoop), sets Gate threshold to -40 dB, applies AI denoise (28 dB limit), gentle 3.2:1 compression, and +6.0 dB intelligibility boost at 4 kHz.',
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 85; nodeStates.hpf.slope = '18 dB/oct'; nodeStates.hpf.qFactor = 0.707;
      nodeStates.gate.thresh = -40; nodeStates.gate.closeThresh = -46; nodeStates.gate.floor = -75;
      nodeStates.denoise.model = 'auto'; nodeStates.denoise.limit = 28; nodeStates.denoise.preset = 'balanced';
      nodeStates.comp.thresh = -18; nodeStates.comp.ratio = 3.2; nodeStates.comp.makeup = 3.5;
      nodeStates.comp.whisperBoost = 5.0; nodeStates.comp.yellTame = 50; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0];
      nodeStates.limiter.ceiling = -1.0; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST; nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  close_noisy: {
    label: 'Mic Close · Noisy Room / Keyboard',
    summary: 'For close mic speech near mechanical keyboards, mouse clicks, or heavy fan noise. Fast-chatter Gate (-36 dB), AI denoise at a 35 dB suppression limit, punchy 3.5:1 compression, and de-mudded EQ with keyboard click roll-off.',
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 90; nodeStates.hpf.slope = '18 dB/oct'; nodeStates.hpf.qFactor = 0.707;
      nodeStates.gate.thresh = -36; nodeStates.gate.closeThresh = -44; nodeStates.gate.floor = -85;
      nodeStates.denoise.model = 'auto'; nodeStates.denoise.limit = 35; nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -20; nodeStates.comp.ratio = 3.5; nodeStates.comp.makeup = 4.0;
      nodeStates.comp.whisperBoost = 5.5; nodeStates.comp.yellTame = 60; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-14.0, -8.0, -5.5, -6.0, -3.0, 1.0, 4.5, 6.0, 1.5, -2.0];
      nodeStates.limiter.ceiling = -1.0; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST; nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  close_construction: {
    label: 'Mic Close · Construction Outside',
    summary: 'Heavy environmental disturbance. The AI denoiser (44 dB limit) removes drills and street rumbles, 100 Hz HPF brickwall roll-off, tight gate floor (-90 dB), and aggressive -15 dB sub-rumble EQ filtration.',
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 100; nodeStates.hpf.slope = '24 dB/oct'; nodeStates.hpf.qFactor = 0.707;
      nodeStates.gate.thresh = -34; nodeStates.gate.closeThresh = -42; nodeStates.gate.floor = -90;
      nodeStates.denoise.model = 'auto'; nodeStates.denoise.limit = 44; nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -19; nodeStates.comp.ratio = 3.8; nodeStates.comp.makeup = 4.0;
      nodeStates.comp.whisperBoost = 6.0; nodeStates.comp.yellTame = 65; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-15.0, -10.0, -6.0, -5.5, -2.5, 0.5, 4.0, 6.0, 2.0, -3.0];
      nodeStates.limiter.ceiling = -1.0; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_FAST; nodeStates.limiter.release = LimiterUiConstants.FAST_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.FAST_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.FAST_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  far_quiet: {
    label: 'Mic Further (30–50cm) · Quiet Room',
    summary: 'For desk stand mics placed 30–50 cm away in a quiet room. Adds +5.0 dB digital preamp lift, sensitive -48 dB Gate, gentle 65 Hz HPF to preserve chest tone, makeup leveling (+6.5 dB), and restorative EQ (+5.5 dB chest warmth, -5.0 dB room boxiness scoop, +6.0 dB clarity).',
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.input.trim = 5.0;
      nodeStates.hpf.cutoff = 65; nodeStates.hpf.slope = '12 dB/oct'; nodeStates.hpf.qFactor = 0.707;
      nodeStates.gate.thresh = -48; nodeStates.gate.closeThresh = -54; nodeStates.gate.hold = 150; nodeStates.gate.release = 200; nodeStates.gate.floor = -40; nodeStates.gate.sidechainEnabled = true; nodeStates.gate.autoFloorMargin = true;
      nodeStates.denoise.model = 'auto'; nodeStates.denoise.limit = 22; nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -26; nodeStates.comp.ratio = 4.5; nodeStates.comp.makeup = 6.5;
      nodeStates.comp.whisperBoost = 8.0; nodeStates.comp.yellTame = 55; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-6.0, 0.0, 5.5, 4.0, -5.0, -2.0, 3.0, 6.0, 2.0, -3.0];
      nodeStates.limiter.ceiling = -0.5; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH; nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
    }
  },
  far_noisy: {
    label: 'Mic Further (30–50cm) · Noisy / Traffic',
    summary: 'For desk mics further away in rooms with street traffic or air conditioning. Balances high digital lift (+4.5 dB) with AI noise removal (40 dB), tighter gate hysteresis, distance warmth compensation, and aggressive room echo cuts.',
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.input.trim = 4.5;
      nodeStates.hpf.cutoff = 85; nodeStates.hpf.slope = '18 dB/oct'; nodeStates.hpf.qFactor = 0.707;
      nodeStates.gate.thresh = -42; nodeStates.gate.closeThresh = -50; nodeStates.gate.floor = -80;
      nodeStates.denoise.model = 'auto'; nodeStates.denoise.limit = 40; nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -24; nodeStates.comp.ratio = 4.0; nodeStates.comp.makeup = 5.5;
      nodeStates.comp.whisperBoost = 7.5; nodeStates.comp.yellTame = 60; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-8.0, -2.0, 5.0, 3.5, -5.5, -2.5, 3.5, 6.0, 1.5, -4.0];
      nodeStates.limiter.ceiling = -0.5; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH; nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
    }
  },
  broadcast_pro: {
    label: 'Pro Broadcast Studio',
    summary: 'Pristine broadcast radio tone. Gentle 75 Hz Butterworth HPF, transparent AI denoise, 4:1 soft-knee broadcast compression, screaming protection (-1.0 dBFS), and classic broadcast EQ (+4.5 dB chest warmth, -4.5 dB proximity scoop, +6.0 dB presence, +3.0 dB air sheen).',
    apply: (nodeStates: NodeStateMap): void => {
      nodeStates.hpf.cutoff = 75; nodeStates.hpf.slope = '12 dB/oct'; nodeStates.hpf.qFactor = 0.707;
      nodeStates.gate.thresh = -44; nodeStates.gate.closeThresh = -50; nodeStates.gate.floor = -70;
      nodeStates.denoise.model = 'auto'; nodeStates.denoise.limit = 24; nodeStates.denoise.preset = 'custom';
      nodeStates.comp.thresh = -22; nodeStates.comp.ratio = 4.0; nodeStates.comp.makeup = 5.0; nodeStates.comp.knee = 8.0;
      nodeStates.comp.whisperBoost = 6.5; nodeStates.comp.yellTame = 55; nodeStates.comp.targetVol = 0.0;
      nodeStates.eq.bandCount = 10;
      nodeStates.eq.frequencies = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      nodeStates.eq.gains = [-12.0, -6.0, 4.5, -4.5, -2.5, 0.0, 3.5, 6.0, 3.0, -1.0];
      nodeStates.limiter.ceiling = -0.5; nodeStates.limiter.reactionMode = LimiterUiConstants.REACTION_SMOOTH; nodeStates.limiter.release = LimiterUiConstants.SMOOTH_RELEASE_MS; nodeStates.limiter.lookahead = LimiterUiConstants.SMOOTH_LOOKAHEAD_MS; nodeStates.limiter.holdMs = LimiterUiConstants.SMOOTH_HOLD_MS;
      nodeStates.input.trim = 0.0;
    }
  },
  custom: {
    label: 'Custom',
    summary: 'Custom per-node tuning is active. Select any overarching preset above to replace node parameters across the chain.',
    apply: null
  }
};
