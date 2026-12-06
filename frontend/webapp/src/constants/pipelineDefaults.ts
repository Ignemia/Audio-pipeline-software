import type { GlobalState, GraphEdge, NodeId, NodeMeta, NodePositionMap, NodeStateMap } from '../types/pipeline';

export const SETTINGS_SCHEMA_FALLBACK_VERSION = 4;

export const WIN_BOUNDS = {
  MIN_W: 720,
  MAX_W: 1600,
  MIN_H: 480,
  MAX_H: 900,
  DEFAULT_W: 1200,
  DEFAULT_H: 800,
} as const;

export const ALL_CANVAS_NODES: readonly NodeId[] = [
  'input',
  'anc_input',
  'anc_filter',
  'aec',
  'gate',
  'denoise',
  'hpf',
  'comp',
  'eq',
  'limiter',
  'output',
];

export const CANONICAL_MAIN_CHAIN: readonly NodeId[] = [
  'input',
  'anc_filter',
  'aec',
  'gate',
  'denoise',
  'hpf',
  'comp',
  'eq',
  'limiter',
  'output',
];

export const COMPRESSOR_UI_CONSTANTS = {
  DETECT_MODE_RMS: 'RMS',
  DETECT_MODE_PEAK: 'Peak',
  DEFAULT_THRESH_DB: -20.0,
  DEFAULT_RATIO: 3.5,
  DEFAULT_KNEE_DB: 6.0,
  DEFAULT_ATTACK_MS: 12.0,
  DEFAULT_RELEASE_MS: 100.0,
  DEFAULT_LOOKAHEAD_MS: 0.0,
  DEFAULT_MAKEUP_DB: 2.5,
  DEFAULT_WHISPER_BOOST_DB: 4.5,
  DEFAULT_YELL_TAME_PCT: 45.0,
  DEFAULT_TARGET_VOL_DB: 0.0,
  DEFAULT_RMS_WINDOW_MS: 10.0,
  DEFAULT_SIDECHAIN_HPF_HZ: 100.0,
  DEFAULT_AUTO_RELEASE: true,
} as const;

export const LIMITER_UI_CONSTANTS = {
  REACTION_FAST: 'fast',
  REACTION_SMOOTH: 'smooth',
  FAST_LOOKAHEAD_MS: 1.5,
  FAST_HOLD_MS: 0.5,
  FAST_RELEASE_MS: 35.0,
  SMOOTH_LOOKAHEAD_MS: 3.0,
  SMOOTH_HOLD_MS: 1.0,
  SMOOTH_RELEASE_MS: 75.0,
  DEFAULT_CEILING_DB: -1.0,
  DEFAULT_RELEASE_MS: 35.0,
  DEFAULT_LOOKAHEAD_MS: 1.5,
  DEFAULT_HOLD_MS: 0.5,
  DEFAULT_TRUE_PEAK: true,
  DEFAULT_AUTO_RELEASE: true,
} as const;

export const NODE_CATALOG_META: Record<NodeId, NodeMeta> = {
  input: { id: 'input', domId: 'node-input', title: 'Mic Input', category: 'io', accentColor: '#38bdf8', removable: false },
  anc_input: { id: 'anc_input', domId: 'node-anc-input', title: 'ANC Ref Mic', category: 'anc', accentColor: '#38bdf8', removable: true },
  anc_filter: { id: 'anc_filter', domId: 'node-anc-filter', title: 'Adaptive ANC', category: 'anc', accentColor: '#11cdef', removable: true },
  aec: { id: 'aec', domId: 'node-aec', title: 'Echo Cancel (AEC)', category: 'aec', accentColor: '#7789f2', removable: true },
  gate: { id: 'gate', domId: 'node-gate', title: 'Noise Gate', category: 'dynamics', accentColor: '#2dce89', removable: true },
  denoise: { id: 'denoise', domId: 'node-denoise', title: 'AI Denoiser', category: 'ai', accentColor: '#f472b6', removable: true },
  hpf: { id: 'hpf', domId: 'node-hpf', title: 'High-Pass Filter', category: 'filter', accentColor: '#fbbf24', removable: true },
  comp: { id: 'comp', domId: 'node-comp', title: 'Compressor', category: 'dynamics', accentColor: '#fb6340', removable: true },
  eq: { id: 'eq', domId: 'node-eq', title: 'Graphic EQ & RTA', category: 'filter', accentColor: '#5e72e4', removable: true },
  limiter: { id: 'limiter', domId: 'node-limiter', title: 'Peak Limiter', category: 'dynamics', accentColor: '#f5365c', removable: true },
  output: { id: 'output', domId: 'node-output', title: 'Virtual Output', category: 'io', accentColor: '#2dce89', removable: false },
};

export function createDefaultNodeStates(): NodeStateMap {
  return {
    input: { dev: 'Default Microphone', trim: 0.0, bypassed: false, dcBlock: true, phaseInvert: false, gainSmoothMs: 5.0 },
    aec: {
      mode: 'basic', cancelSpeakerLoop: true, refDevice: 'default', aecStrength: 75, tailMs: 128,
      delayMode: 'auto', manualDelayMs: 0, stepSize: 0.45, dtdSensitivity: 0.55, resDepthDb: 18,
      gainFloorDb: -24, dereverbEnabled: false, dereverbStrength: 45, roomRt60Ms: 450, earlyReflectMs: 32,
      divergenceGuard: true, bypassed: false,
    },
    anc_input: { mode: 'basic', dev: 'Rear Ambient Mic', trim: 0.0, delayComp: 2.5, phaseInvert: false, bypassed: false },
    anc_filter: {
      mode: 'basic', strength: 85, depthDb: -18.0, phaseAlign: 0.0, leakProtect: 45,
      filterBand: 'Full Band (40 Hz - 8 kHz)', filterOrder: '128 Taps (NLMS)', muStep: 0.015, bypassed: false,
    },
    gate: {
      mode: 'basic', thresh: -48.0, closeThresh: -54.0, attack: 2.0, hold: 150, release: 200, floor: -40,
      detectMode: 'RMS', rmsWindowMs: 15.0, sidechainEnabled: true, sidechainHpfHz: 250.0, sidechainLpfHz: 4500.0,
      autoFloorMargin: true, bypassed: false,
    },
    denoise: {
      mode: 'basic', model: 'RNNoise', limit: 28, quality: 'float32', hopSize: '10 ms (480 spl)',
      sampleLength: '5 seconds', vadThresh: 0.5, bypassed: false,
    },
    hpf: { mode: 'basic', cutoff: 85, slope: '18 dB/oct', qFactor: 0.707, bypassed: false },
    comp: {
      mode: 'basic',
      thresh: COMPRESSOR_UI_CONSTANTS.DEFAULT_THRESH_DB,
      ratio: COMPRESSOR_UI_CONSTANTS.DEFAULT_RATIO,
      knee: COMPRESSOR_UI_CONSTANTS.DEFAULT_KNEE_DB,
      attack: COMPRESSOR_UI_CONSTANTS.DEFAULT_ATTACK_MS,
      release: COMPRESSOR_UI_CONSTANTS.DEFAULT_RELEASE_MS,
      lookahead: COMPRESSOR_UI_CONSTANTS.DEFAULT_LOOKAHEAD_MS,
      makeup: COMPRESSOR_UI_CONSTANTS.DEFAULT_MAKEUP_DB,
      whisperBoost: COMPRESSOR_UI_CONSTANTS.DEFAULT_WHISPER_BOOST_DB,
      yellTame: COMPRESSOR_UI_CONSTANTS.DEFAULT_YELL_TAME_PCT,
      targetVol: COMPRESSOR_UI_CONSTANTS.DEFAULT_TARGET_VOL_DB,
      detectMode: COMPRESSOR_UI_CONSTANTS.DETECT_MODE_RMS,
      rmsWindowMs: COMPRESSOR_UI_CONSTANTS.DEFAULT_RMS_WINDOW_MS,
      sidechainHpfHz: COMPRESSOR_UI_CONSTANTS.DEFAULT_SIDECHAIN_HPF_HZ,
      autoRelease: COMPRESSOR_UI_CONSTANTS.DEFAULT_AUTO_RELEASE,
      bypassed: false,
    },
    eq: {
      mode: 'basic', bandCount: 10,
      frequencies: [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
      gains: [-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0],
      curveType: 'bezier', lockHorizontal: true, lockVertical: false, outGain: 0.0, bypassed: false,
    },
    limiter: {
      mode: 'basic',
      ceiling: LIMITER_UI_CONSTANTS.DEFAULT_CEILING_DB,
      release: LIMITER_UI_CONSTANTS.DEFAULT_RELEASE_MS,
      lookahead: LIMITER_UI_CONSTANTS.DEFAULT_LOOKAHEAD_MS,
      holdMs: LIMITER_UI_CONSTANTS.DEFAULT_HOLD_MS,
      reactionMode: LIMITER_UI_CONSTANTS.REACTION_FAST,
      truePeak: LIMITER_UI_CONSTANTS.DEFAULT_TRUE_PEAK,
      autoRelease: LIMITER_UI_CONSTANTS.DEFAULT_AUTO_RELEASE,
      bypassed: false,
    },
    output: { dest: 'VB-Cable In', gain: 0.0, outputCap: 0.0, gainSmoothMs: 5.0, bypassed: false },
  };
}

export function createDefaultGlobalState(): GlobalState {
  return {
    appMode: 'basic',
    activeOverarching: 'close_balanced',
    hardwareTier: 'high',
    mic: 'Default Microphone',
    inputDeviceIndex: null,
    phones: 'Default Output',
    buffer: '128',
  };
}

export function createDefaultNodePositions(): NodePositionMap {
  return {
    input: { x: 40, y: 70 },
    aec: { x: 260, y: 70 },
    gate: { x: 480, y: 70 },
    denoise: { x: 700, y: 70 },
    hpf: { x: 920, y: 70 },
    anc_input: { x: 40, y: 225 },
    anc_filter: { x: 260, y: 225 },
    comp: { x: 40, y: 380 },
    eq: { x: 260, y: 380 },
    limiter: { x: 480, y: 380 },
    output: { x: 700, y: 380 },
  };
}

export function createDefaultGraphEdges(): GraphEdge[] {
  return [
    { id: 'def_1', fromNode: 'input', fromPin: 'pin-out', toNode: 'aec', toPin: 'pin-in', isAnc: false },
    { id: 'def_2', fromNode: 'aec', fromPin: 'pin-out', toNode: 'gate', toPin: 'pin-in', isAnc: false },
    { id: 'def_3', fromNode: 'gate', fromPin: 'pin-out', toNode: 'denoise', toPin: 'pin-in', isAnc: false },
    { id: 'def_4', fromNode: 'denoise', fromPin: 'pin-out', toNode: 'hpf', toPin: 'pin-in', isAnc: false },
    { id: 'def_5', fromNode: 'hpf', fromPin: 'pin-out', toNode: 'comp', toPin: 'pin-in', isAnc: false },
    { id: 'def_6', fromNode: 'comp', fromPin: 'pin-out', toNode: 'eq', toPin: 'pin-in', isAnc: false },
    { id: 'def_7', fromNode: 'eq', fromPin: 'pin-out', toNode: 'limiter', toPin: 'pin-in', isAnc: false },
    { id: 'def_8', fromNode: 'limiter', fromPin: 'pin-out', toNode: 'output', toPin: 'pin-in', isAnc: false },
  ];
}
