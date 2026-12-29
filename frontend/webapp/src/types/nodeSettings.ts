import type { ConfigMode, SpeechGateFailPolicy, SpeechGateMode, SpeechGatePresetId, VadBackendId } from './pipeline';

/** What every node with typed settings has. */
interface NodeSettings {
  mode: ConfigMode;
  bypassed: boolean;
}

/** The settings of the echo canceller. */
export interface AecSettings extends NodeSettings {
  cancelSpeakerLoop: boolean;
  refDevice: string;
  aecStrength: number;
  tailMs: number;
  delayMode: string;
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
  detectMode: string;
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
  singingOpensGate: boolean;
  pttReleaseAlign: boolean;
  lookaheadMs: number;
  attackMs: number;
  releaseMs: number;
  smoothMs: number;
  floorDb: number;
  minLevelDb: number;
  modelPath: string;
}

/** The nodes whose settings have a type of their own. */
export interface TypedNodeSettings {
  aec: AecSettings;
  gate: GateSettings;
  speech_gate: SpeechGateSettings;
}
