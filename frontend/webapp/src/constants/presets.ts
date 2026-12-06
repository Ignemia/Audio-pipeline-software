import type { NodeId, NodeStateMap } from '../types/pipeline';
import { LIMITER_UI_CONSTANTS } from './pipelineDefaults';

export interface PresetOption {
  label: string;
  values: Record<string, unknown>;
}

export const COMPRESSOR_PRESETS: Record<string, PresetOption> = {
  balanced: {
    label: 'Balanced Streamer · Natural Speaking Dynamics',
    values: {
      thresh: -20.0, ratio: 3.5, knee: 6.0, attack: 12.0, release: 100.0, lookahead: 0.0,
      makeup: 2.5, whisperBoost: 4.5, yellTame: 45.0, targetVol: 0.0,
      detectMode: 'RMS', rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true,
    },
  },
  uniform: {
    label: 'Uniform Vocal · Boost Whispers & Cap Yells',
    values: {
      thresh: -24.0, ratio: 4.5, knee: 8.0, attack: 8.0, release: 90.0, lookahead: 0.0,
      makeup: 4.0, whisperBoost: 7.0, yellTame: 70.0, targetVol: 0.0,
      detectMode: 'RMS', rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true,
    },
  },
  whispers: {
    label: 'Boost Whispers · Late Night & Quiet Speech',
    values: {
      thresh: -26.0, ratio: 3.5, knee: 10.0, attack: 12.0, release: 110.0, lookahead: 0.0,
      makeup: 4.5, whisperBoost: 9.0, yellTame: 35.0, targetVol: 0.0,
      detectMode: 'RMS', rmsWindowMs: 12.0, sidechainHpfHz: 100.0, autoRelease: true,
    },
  },
  yells: {
    label: 'Limit Yells · Rage Screams & Laugh Tamer',
    values: {
      thresh: -16.0, ratio: 7.0, knee: 4.0, attack: 4.0, release: 65.0, lookahead: 0.0,
      makeup: 1.5, whisperBoost: 1.5, yellTame: 90.0, targetVol: 0.0,
      detectMode: 'RMS', rmsWindowMs: 5.0, sidechainHpfHz: 120.0, autoRelease: true,
    },
  },
  broadcast: {
    label: 'Pro Broadcast Radio · Tight FM Presence',
    values: {
      thresh: -21.0, ratio: 4.0, knee: 8.0, attack: 10.0, release: 110.0, lookahead: 0.0,
      makeup: 3.5, whisperBoost: 4.0, yellTame: 60.0, targetVol: 0.0,
      detectMode: 'RMS', rmsWindowMs: 10.0, sidechainHpfHz: 90.0, autoRelease: true,
    },
  },
  gentle: {
    label: 'Gentle Natural Voice · Minimal Leveling',
    values: {
      thresh: -15.0, ratio: 2.2, knee: 6.0, attack: 18.0, release: 130.0, lookahead: 0.0,
      makeup: 1.0, whisperBoost: 0.0, yellTame: 15.0, targetVol: 0.0,
      detectMode: 'RMS', rmsWindowMs: 15.0, sidechainHpfHz: 80.0, autoRelease: true,
    },
  },
};

export const LIMITER_PRESETS: Record<string, PresetOption> = {
  gamer_scream: {
    label: 'Gamer Scream Shield (-1.0 dBTP · Fast 35 ms)',
    values: { ceiling: -1.0, lookahead: 1.5, holdMs: 0.5, release: 35.0, reactionMode: 'fast', truePeak: true, autoRelease: true },
  },
  opus_discord_safe: {
    label: 'Opus / Discord Safe (-1.5 dBTP · Encoder Headroom)',
    values: { ceiling: -1.5, lookahead: 1.5, holdMs: 0.75, release: 40.0, reactionMode: 'fast', truePeak: true, autoRelease: true },
  },
  headphone_safe: {
    label: 'Headphone / IEM Ear Guard (-3.0 dBTP · Ultra-Safe)',
    values: { ceiling: -3.0, lookahead: 2.0, holdMs: 1.0, release: 50.0, reactionMode: 'fast', truePeak: true, autoRelease: true },
  },
  broadcast_master: {
    label: 'Uniform Broadcast Master (-1.0 dBTP · Smooth 75 ms)',
    values: { ceiling: -1.0, lookahead: 3.0, holdMs: 1.0, release: 75.0, reactionMode: 'smooth', truePeak: true, autoRelease: true },
  },
  loud_max: {
    label: 'Maximum Digital Loudness (-0.3 dBTP · True Peak)',
    values: { ceiling: -0.3, lookahead: 1.0, holdMs: 0.5, release: 40.0, reactionMode: 'fast', truePeak: true, autoRelease: true },
  },
};

export const GATE_FLOOR_CHIPS = [
  { db: -18, label: 'Natural Broadcast (-18 dB)' },
  { db: -40, label: 'Clean Room (-40 dB)' },
  { db: -80, label: 'Hard Mute (-80 dB)' },
] as const;

export const LIMITER_CEILING_CHIPS = [
  { db: -3.0, label: 'Headphones (-3.0)' },
  { db: -1.5, label: 'Opus / Discord (-1.5)' },
  { db: -1.0, label: 'Gamer / Broadcast (-1.0)' },
  { db: -0.3, label: 'Loud Max (-0.3)' },
] as const;

export interface OverarchingPreset {
  label: string;
  summary: string;
  apply: ((nodes: NodeStateMap) => void) | null;
}

export const OVERARCHING_PRESETS: Record<string, OverarchingPreset> = {
  close_balanced: {
    label: 'Mic Close · Balanced',
    summary: 'Tuned for mics 5–10 cm from mouth with 85 Hz HPF, -40 dB Gate, RNNoise, 3.2:1 compression, and +6 dB presence.',
    apply: (nodes) => {
      Object.assign(nodes.hpf, { cutoff: 85, slope: '18 dB/oct' });
      Object.assign(nodes.gate, { thresh: -40, closeThresh: -46, floor: -75 });
      Object.assign(nodes.denoise, { model: 'RNNoise', limit: 28 });
      Object.assign(nodes.comp, { thresh: -18, ratio: 3.2, makeup: 3.5, whisperBoost: 5.0, yellTame: 50, targetVol: 0.0 });
      Object.assign(nodes.eq, { bandCount: 10, frequencies: [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], gains: [-14, -8, -5, -6, -2, 1, 4, 6, 2.5, 0] });
      Object.assign(nodes.limiter, { ceiling: -1.0, reactionMode: LIMITER_UI_CONSTANTS.REACTION_FAST, release: 35, lookahead: 1.5, holdMs: 0.5 });
      nodes.input.trim = 0.0;
    },
  },
  close_noisy: {
    label: 'Mic Close · Noisy Room / Keyboard',
    summary: 'Close speech near mechanical keyboards or fans: -36 dB fast gate, 35 dB RNNoise, 3.5:1 compression, click roll-off.',
    apply: (nodes) => {
      Object.assign(nodes.hpf, { cutoff: 90, slope: '18 dB/oct' });
      Object.assign(nodes.gate, { thresh: -36, closeThresh: -44, floor: -85 });
      Object.assign(nodes.denoise, { model: 'RNNoise', limit: 35 });
      Object.assign(nodes.comp, { thresh: -20, ratio: 3.5, makeup: 4.0, whisperBoost: 5.5, yellTame: 60, targetVol: 0.0 });
      Object.assign(nodes.eq, { bandCount: 10, frequencies: [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], gains: [-14, -8, -5.5, -6, -3, 1, 4.5, 6, 1.5, -2] });
      Object.assign(nodes.limiter, { ceiling: -1.0, reactionMode: LIMITER_UI_CONSTANTS.REACTION_FAST, release: 35, lookahead: 1.5, holdMs: 0.5 });
      nodes.input.trim = 0.0;
    },
  },
  far_quiet: {
    label: 'Mic Further (30–50cm) · Quiet Room',
    summary: 'Desk mics 30–50 cm away: +5 dB preamp lift, sensitive -48 dB Gate, 65 Hz HPF, +6.5 dB makeup, chest warmth.',
    apply: (nodes) => {
      nodes.input.trim = 5.0;
      Object.assign(nodes.hpf, { cutoff: 65, slope: '12 dB/oct' });
      Object.assign(nodes.gate, { thresh: -48, closeThresh: -54, hold: 150, release: 200, floor: -40 });
      Object.assign(nodes.denoise, { model: 'RNNoise', limit: 22 });
      Object.assign(nodes.comp, { thresh: -26, ratio: 4.5, makeup: 6.5, whisperBoost: 8.0, yellTame: 55, targetVol: 0.0 });
      Object.assign(nodes.eq, { bandCount: 10, frequencies: [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], gains: [-6, 0, 5.5, 4, -5, -2, 3, 6, 2, -3] });
      Object.assign(nodes.limiter, { ceiling: -0.5, reactionMode: LIMITER_UI_CONSTANTS.REACTION_SMOOTH, release: 75, lookahead: 3.0, holdMs: 1.0 });
    },
  },
  broadcast_pro: {
    label: 'Pro Broadcast Studio',
    summary: 'Radio presence: 75 Hz HPF, transparent RNNoise, 4:1 soft-knee compression, -1 dBTP limiter.',
    apply: (nodes) => {
      Object.assign(nodes.hpf, { cutoff: 75, slope: '12 dB/oct' });
      Object.assign(nodes.gate, { thresh: -44, closeThresh: -50, floor: -70 });
      Object.assign(nodes.denoise, { model: 'RNNoise', limit: 24 });
      Object.assign(nodes.comp, { thresh: -22, ratio: 4.0, makeup: 5.0, knee: 8.0, whisperBoost: 6.5, yellTame: 55, targetVol: 0.0 });
      Object.assign(nodes.eq, { bandCount: 10, frequencies: [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], gains: [-12, -6, 4.5, -4.5, -2.5, 0, 3.5, 6, 3, -1] });
      Object.assign(nodes.limiter, { ceiling: -0.5, reactionMode: LIMITER_UI_CONSTANTS.REACTION_SMOOTH, release: 75, lookahead: 3.0, holdMs: 1.0 });
      nodes.input.trim = 0.0;
    },
  },
  custom: {
    label: 'Custom',
    summary: 'Custom per-node tuning active.',
    apply: null,
  },
};

export function getPresetsForNode(nodeId: NodeId): Record<string, PresetOption> {
  if (nodeId === 'comp') return COMPRESSOR_PRESETS;
  if (nodeId === 'limiter') return LIMITER_PRESETS;
  return {};
}
