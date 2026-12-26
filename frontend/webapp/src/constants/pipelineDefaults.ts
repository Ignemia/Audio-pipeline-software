import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import { CompressorUiConstants, LimiterUiConstants } from './dspUiConstants';
import { DEFAULT_CURVE_TYPE } from './eqCurveTypes';
import { DEFAULT_BANDS, NAMED_BANDS } from './eqLimits';
import type { GlobalState, GraphEdge, NodeId, NodeMeta, NodePositionMap, NodeStateMap } from '../types/pipeline';

export const SETTINGS_SCHEMA_FALLBACK_VERSION = 8;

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
  input: { id: 'input', domId: 'node-input', title: 'Mic Input', cardTitle: 'Mic Input', dot: 'dot-io', pins: 'out', removable: false, removeTitle: '' },
  anc_input: { id: 'anc_input', domId: 'node-anc-input', title: 'ANC Mic Input', cardTitle: 'ANC Mic Input', dot: 'dot-anc-in', pins: 'out', removable: true, removeTitle: 'Remove ANC Mic Input' },
  anc_filter: { id: 'anc_filter', domId: 'node-anc-filter', title: 'ANC Filter', cardTitle: 'ANC Filter', dot: 'dot-anc', pins: 'two-in', removable: true, removeTitle: 'Remove ANC Filter' },
  aec: { id: 'aec', domId: 'node-aec', title: 'Echo Cancellation', cardTitle: 'Echo Cancellation', dot: 'dot-aec', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  gate: { id: 'gate', domId: 'node-gate', title: 'Noise Gate', cardTitle: 'Noise Gate', dot: 'dot-dynamics', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  speech_gate: { id: 'speech_gate', domId: 'node-speech-gate', title: 'Speech Gate (VAD)', cardTitle: 'Speech Gate', dot: 'dot-ai', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  denoise: { id: 'denoise', domId: 'node-denoise', title: 'AI Denoise', cardTitle: 'AI Denoise', dot: 'dot-ai', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  hpf: { id: 'hpf', domId: 'node-hpf', title: 'High-Pass Filter', cardTitle: 'High-Pass', dot: 'dot-filter', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  comp: { id: 'comp', domId: 'node-comp', title: 'Compressor', cardTitle: 'Compressor', dot: 'dot-dynamics', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  eq: { id: 'eq', domId: 'node-eq', title: 'Graphic EQ', cardTitle: 'Graphic EQ', dot: 'dot-filter', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  limiter: { id: 'limiter', domId: 'node-limiter', title: 'Peak Limiter', cardTitle: 'Limiter', dot: 'dot-dynamics', pins: 'in-out', removable: true, removeTitle: 'Remove from pipeline' },
  output: { id: 'output', domId: 'node-output', title: 'Virtual Output', cardTitle: 'Virtual Cable', dot: 'dot-io', pins: 'in', removable: false, removeTitle: '' },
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
    input: { x: 40, y: 70 },
    gate: { x: 300, y: 70 },
    aec: { x: 520, y: 70 },
    hpf: { x: 745, y: 70 },
    speech_gate: { x: 975, y: 70 },
    denoise: { x: 975, y: 235 },
    limiter: { x: 745, y: 235 },
    comp: { x: 520, y: 235 },
    output: { x: 300, y: 235 },
    anc_input: { x: 40, y: 390 },
    anc_filter: { x: 260, y: 390 },
    eq: { x: 860, y: 390 },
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
