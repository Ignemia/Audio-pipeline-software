import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import { CompressorUiConstants, LimiterUiConstants } from './dspUiConstants';
import { DEFAULT_CURVE_TYPE } from './eqCurveTypes';
import { DEFAULT_BANDS, NAMED_BANDS } from './eqLimits';
import type { GlobalState, GraphEdge, NodeId, NodeMeta, NodePositionMap, NodeStateMap } from '../types/pipeline';

export const SETTINGS_SCHEMA_FALLBACK_VERSION = 9;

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
  'speech_gate',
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
  'gate',
  'aec',
  'hpf',
  'speech_gate',
  'denoise',
  'eq',
  'limiter',
  'comp',
  'output',
];

export const NODE_CATALOG_META: Record<NodeId, NodeMeta> = {
  input: { id: 'input', domId: 'node-input', title: 'Mic Input', cardTitle: 'Mic Input', category: 'io', pins: 'out', removable: false },
  anc_input: { id: 'anc_input', domId: 'node-anc-input', title: 'ANC Mic Input', cardTitle: 'ANC Mic Input', category: 'io', pins: 'out', removable: true },
  anc_filter: { id: 'anc_filter', domId: 'node-anc-filter', title: 'ANC Filter', cardTitle: 'ANC Filter', category: 'filter', pins: 'two-in', removable: true },
  aec: { id: 'aec', domId: 'node-aec', title: 'Echo Cancellation', cardTitle: 'Echo Cancellation', category: 'echo', pins: 'in-out', removable: true },
  gate: { id: 'gate', domId: 'node-gate', title: 'Noise Gate', cardTitle: 'Noise Gate', category: 'dynamics', pins: 'in-out', removable: true },
  speech_gate: { id: 'speech_gate', domId: 'node-speech-gate', title: 'Speech Gate (VAD)', cardTitle: 'Speech Gate', category: 'ai', pins: 'in-out', removable: true },
  denoise: { id: 'denoise', domId: 'node-denoise', title: 'AI Denoise', cardTitle: 'AI Denoise', category: 'ai', pins: 'in-out', removable: true },
  hpf: { id: 'hpf', domId: 'node-hpf', title: 'High-Pass Filter', cardTitle: 'High-Pass', category: 'filter', pins: 'in-out', removable: true },
  comp: { id: 'comp', domId: 'node-comp', title: 'Compressor', cardTitle: 'Compressor', category: 'dynamics', pins: 'in-out', removable: true },
  eq: { id: 'eq', domId: 'node-eq', title: 'Graphic EQ', cardTitle: 'Graphic EQ', category: 'filter', pins: 'in-out', removable: true },
  limiter: { id: 'limiter', domId: 'node-limiter', title: 'Peak Limiter', cardTitle: 'Limiter', category: 'dynamics', pins: 'in-out', removable: true },
  output: { id: 'output', domId: 'node-output', title: 'Virtual Output', cardTitle: 'Virtual Cable', category: 'io', pins: 'in', removable: false },
};

export function createDefaultNodeStates(): NodeStateMap {
  return {
    input: { dev: '', trim: 0.0, bypassed: false, dcBlock: true, phaseInvert: false, gainSmoothMs: 5.0 },
    aec: {
      mode: 'basic', cancelSpeakerLoop: true, refDevice: 'default', aecStrength: 75, tailMs: 128,
      delayMode: 'auto', manualDelayMs: 0, stepSize: 0.45, dtdSensitivity: 0.55, resDepthDb: 18,
      gainFloorDb: -24, dereverbEnabled: false, dereverbStrength: 45, roomRt60Ms: 450, earlyReflectMs: 32,
      divergenceGuard: true, bypassed: false,
    },
    anc_input: { mode: 'basic', dev: 'Realtek Audio (Rear Ambient Mic)', trim: 0.0, delayComp: 2.5, phaseInvert: false, bypassed: false },
    anc_filter: {
      mode: 'basic', strength: 85, depthDb: -18.0, phaseAlign: 0.0, leakProtect: 45,
      filterBand: 'Full Band (40 Hz - 8 kHz)', filterOrder: '128 Taps (NLMS)', muStep: 0.015, bypassed: false,
    },
    gate: {
      mode: 'basic', thresh: -48.0, closeThresh: -54.0, attack: 2.0, hold: 150, release: 200, floor: -40,
      detectMode: 'RMS', rmsWindowMs: 15.0, sidechainEnabled: true, sidechainHpfHz: 250.0, sidechainLpfHz: 4500.0,
      autoFloorMargin: true, lookaheadMs: 20, bypassed: false,
    },
    speech_gate: {
      mode: 'basic', preset: 'conversation', sensitivity: 50, gateMode: 'gate', failPolicy: 'fail_open',
      backend: 'silero_onnx', onThresh: 0.5, offThresh: 0.35, onsetMs: 40, hangoverMs: 300, minHoldMs: 150,
      singingOpensGate: false, pttReleaseAlign: true, lookaheadMs: 120, attackMs: 5, releaseMs: 40,
      smoothMs: 20, floorDb: -120, minLevelDb: -50, modelPath: '', bypassed: false,
    },
    denoise: {
      mode: 'basic', model: 'auto', limit: 28, preset: 'balanced', failPolicy: 'dry', stabilityMs: 0,
      device: 'auto', gpuPriority: 'auto', bypassed: false,
    },
    hpf: { mode: 'basic', cutoff: 85, slope: '18 dB/oct', qFactor: 0.707, bypassed: false },
    comp: {
      mode: 'basic',
      thresh: CompressorUiConstants.DEFAULT_THRESH_DB,
      ratio: CompressorUiConstants.DEFAULT_RATIO,
      knee: CompressorUiConstants.DEFAULT_KNEE_DB,
      attack: CompressorUiConstants.DEFAULT_ATTACK_MS,
      release: CompressorUiConstants.DEFAULT_RELEASE_MS,
      lookahead: CompressorUiConstants.DEFAULT_LOOKAHEAD_MS,
      makeup: CompressorUiConstants.DEFAULT_MAKEUP_DB,
      whisperBoost: CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB,
      yellTame: CompressorUiConstants.DEFAULT_YELL_TAME_PCT,
      targetVol: CompressorUiConstants.DEFAULT_TARGET_VOL_DB,
      detectMode: CompressorUiConstants.DETECT_MODE_RMS,
      rmsWindowMs: CompressorUiConstants.DEFAULT_RMS_WINDOW_MS,
      sidechainHpfHz: CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ,
      autoRelease: CompressorUiConstants.DEFAULT_AUTO_RELEASE,
      bypassed: false,
    },
    eq: {
      mode: 'basic', bandCount: DEFAULT_BANDS, frequencies: [...NAMED_BANDS[DEFAULT_BANDS]],
      gains: new Array<number>(DEFAULT_BANDS).fill(0), slopes: new Array<number>(DEFAULT_BANDS).fill(0),
      slopeManual: new Array<number>(DEFAULT_BANDS).fill(0),
      curveType: DEFAULT_CURVE_TYPE, lockHorizontal: true, lockVertical: false, outGain: 0.0, bypassed: false,
    },
    limiter: {
      mode: 'basic',
      ceiling: LimiterUiConstants.DEFAULT_CEILING_DB,
      release: LimiterUiConstants.DEFAULT_RELEASE_MS,
      lookahead: LimiterUiConstants.DEFAULT_LOOKAHEAD_MS,
      holdMs: LimiterUiConstants.DEFAULT_HOLD_MS,
      reactionMode: LimiterUiConstants.REACTION_FAST,
      truePeak: LimiterUiConstants.DEFAULT_TRUE_PEAK,
      autoRelease: LimiterUiConstants.DEFAULT_AUTO_RELEASE,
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
    gameWarning: true,
    mic: '',
    inputDeviceIndex: null,
    phones: MonitorOutputDeviceCatalog.DEFAULT_LABEL,
    buffer: '128',
  };
}

export function createDefaultNodePositions(): NodePositionMap {
  return {
    input: { x: 57, y: 40 },
    gate: { x: 340, y: 40 },
    aec: { x: 623, y: 40 },
    hpf: { x: 906, y: 40 },
    speech_gate: { x: 906, y: 234 },
    denoise: { x: 623, y: 234 },
    eq: { x: 340, y: 234 },
    limiter: { x: 57, y: 234 },
    comp: { x: 57, y: 428 },
    output: { x: 340, y: 428 },
    anc_input: { x: 623, y: 428 },
    anc_filter: { x: 906, y: 428 },
  };
}

export function createDefaultGraphEdges(): GraphEdge[] {
  return [
    { id: 'def_1', fromNode: 'input', fromPin: 'pin-out', toNode: 'gate', toPin: 'pin-in', isAnc: false },
    { id: 'def_2', fromNode: 'gate', fromPin: 'pin-out', toNode: 'aec', toPin: 'pin-in', isAnc: false },
    { id: 'def_3', fromNode: 'aec', fromPin: 'pin-out', toNode: 'hpf', toPin: 'pin-in', isAnc: false },
    { id: 'def_4', fromNode: 'hpf', fromPin: 'pin-out', toNode: 'speech_gate', toPin: 'pin-in', isAnc: false },
    { id: 'def_5', fromNode: 'speech_gate', fromPin: 'pin-out', toNode: 'denoise', toPin: 'pin-in', isAnc: false },
    { id: 'def_6', fromNode: 'denoise', fromPin: 'pin-out', toNode: 'eq', toPin: 'pin-in', isAnc: false },
    { id: 'def_7', fromNode: 'eq', fromPin: 'pin-out', toNode: 'limiter', toPin: 'pin-in', isAnc: false },
    { id: 'def_8', fromNode: 'limiter', fromPin: 'pin-out', toNode: 'comp', toPin: 'pin-in', isAnc: false },
    { id: 'def_9', fromNode: 'comp', fromPin: 'pin-out', toNode: 'output', toPin: 'pin-in', isAnc: false },
  ];
}
