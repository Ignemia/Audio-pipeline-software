import type { DenoisePresetId } from '../constants/denoiseConstants';
import type { EqCurveType } from '../constants/eqCurveTypes';
import type { HpfSlope } from '../constants/hpfUiConstants';
import type { DenoiseEngineId, DenoiseFailPolicy, DenoiseGpuPriority } from '../workstation/denoiseApi';
import type { DetectMode, EchoDelayMode, LimiterReactionMode } from './nodeChoices';
import type { ConfigMode, NodeId, SpeechGateFailPolicy, SpeechGateMode, SpeechGatePresetId, VadBackendId } from './pipeline';

/** What every node has. */
interface SwitchableSettings {
  bypassed: boolean;
}

/** What every node with a Basic and an Advanced side has. */
interface NodeSettings extends SwitchableSettings {
  mode: ConfigMode;
}

/** The settings of the microphone. */
export interface InputSettings extends SwitchableSettings {
  dev: string;
  trim: number;
  dcBlock: boolean;
  phaseInvert: boolean;
  gainSmoothMs: number;
}

/** The settings of the virtual output. */
export interface OutputSettings extends SwitchableSettings {
  dest: string;
  gain: number;
  outputCap: number;
  gainSmoothMs: number;
}

/** The settings of the reference microphone. */
export interface AncInputSettings extends NodeSettings {
  dev: string;
  trim: number;
  delayComp: number;
  phaseInvert: boolean;
}

/** The settings of the noise cancellation with the reference microphone. */
export interface AncFilterSettings extends NodeSettings {
  strength: number;
  depthDb: number;
  phaseAlign: number;
  leakProtect: number;
  filterBand: string;
  filterOrder: string;
  muStep: number;
}

/** The settings of the echo canceller. */
export interface AecSettings extends NodeSettings {
  cancelSpeakerLoop: boolean;
  refDevice: string;
  aecStrength: number;
  tailMs: number;
  delayMode: EchoDelayMode;
  manualDelayMs: number;
  stepSize: number;
  dtdSensitivity: number;
  resDepthDb: number;
  gainFloorDb: number;
  dereverbEnabled: boolean;
  dereverbStrength: number;
  roomRt60Ms: number;
  earlyReflectMs: number;
  divergenceGuard: boolean;
}

/** The settings of the noise gate. */
export interface GateSettings extends NodeSettings {
  thresh: number;
  closeThresh: number;
  attack: number;
  hold: number;
  release: number;
  floor: number;
  detectMode: DetectMode;
  rmsWindowMs: number;
  sidechainEnabled: boolean;
  sidechainHpfHz: number;
  sidechainLpfHz: number;
  autoFloorMargin: boolean;
  lookaheadMs: number;
}

/** The settings of the speech gate. */
export interface SpeechGateSettings extends NodeSettings {
  preset: SpeechGatePresetId;
  sensitivity: number;
  gateMode: SpeechGateMode;
  failPolicy: SpeechGateFailPolicy;
  backend: VadBackendId;
  onThresh: number;
  offThresh: number;
  onsetMs: number;
  hangoverMs: number;
  minHoldMs: number;
  pttReleaseAlign: boolean;
  lookaheadMs: number;
  attackMs: number;
  releaseMs: number;
  smoothMs: number;
  floorDb: number;
  minLevelDb: number;
}

/** The settings of the noise removal. */
export interface DenoiseSettings extends NodeSettings {
  model: DenoiseEngineId;
  limit: number;
  preset: DenoisePresetId | 'custom';
  failPolicy: DenoiseFailPolicy;
  stabilityMs: number;
  /** The key of the device it runs on, or 'auto'. */
  device: string;
  gpuPriority: DenoiseGpuPriority;
}

/** The settings of the high-pass filter. */
export interface HpfSettings extends NodeSettings {
  cutoff: number;
  slope: HpfSlope;
  qFactor: number;
}

/** The settings of the compressor. */
export interface CompSettings extends NodeSettings {
  thresh: number;
  ratio: number;
  knee: number;
  attack: number;
  release: number;
  lookahead: number;
  makeup: number;
  whisperBoost: number;
  yellTame: number;
  targetVol: number;
  detectMode: DetectMode;
  rmsWindowMs: number;
  sidechainHpfHz: number;
  autoRelease: boolean;
}

/** The settings of the equalizer. */
export interface EqSettings extends NodeSettings {
  bandCount: number;
  frequencies: number[];
  gains: number[];
  slopes: number[];
  /** 1 for a slope set by hand, else 0. */
  slopeManual: number[];
  curveType: EqCurveType;
  lockHorizontal: boolean;
  lockVertical: boolean;
  outGain: number;
}

/** The settings of the limiter. */
export interface LimiterSettings extends NodeSettings {
  ceiling: number;
  release: number;
  lookahead: number;
  holdMs: number;
  reactionMode: LimiterReactionMode;
  truePeak: boolean;
  autoRelease: boolean;
}

/** The settings of each node. */
export interface TypedNodeSettings extends Record<NodeId, SwitchableSettings> {
  input: InputSettings;
  anc_input: AncInputSettings;
  anc_filter: AncFilterSettings;
  aec: AecSettings;
  gate: GateSettings;
  speech_gate: SpeechGateSettings;
  denoise: DenoiseSettings;
  hpf: HpfSettings;
  comp: CompSettings;
  eq: EqSettings;
  limiter: LimiterSettings;
  output: OutputSettings;
}
