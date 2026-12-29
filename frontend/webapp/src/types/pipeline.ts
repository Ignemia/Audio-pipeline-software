/** Level of detail of the settings. */
import type { OverarchingPresetId } from '../constants/overarchingPresets';

export type ConfigMode = 'basic' | 'adv';
/** The ways of hearing; mirrors AuditionMode of the app. */
export const AUDITION_MODES = ['output', 'input', 'solo', 'multi'] as const;
export type AuditionMode = (typeof AUDITION_MODES)[number];
/** The inputs of a node a wire can end at; mirrors InputPortRole of the app. */
export type InputPortRole = 'main' | 'anc';
export const HARDWARE_TIERS = ['budget', 'mid', 'high'] as const;
/** Class of the computer that is assumed. */
export type HardwareTier = (typeof HARDWARE_TIERS)[number];
/** What the speech gate hears now. */
export type VoiceActivityState = 'SILENT' | 'ONSET_DEBOUNCE' | 'ACTIVE' | 'HANGOVER';

/** The nodes of the pipeline. */
export type NodeId =
  | 'input'
  | 'anc_input'
  | 'anc_filter'
  | 'aec'
  | 'gate'
  | 'speech_gate'
  | 'denoise'
  | 'hpf'
  | 'comp'
  | 'eq'
  | 'limiter'
  | 'output';

/** Settings of one node, as the page holds them. */
export interface NodeBaseState {
  mode?: ConfigMode;
  bypassed: boolean;
  _activePreset?: string | null;
  [key: string]: unknown;
}

/** The settings of every node. */
export type NodeStateMap = Record<NodeId, NodeBaseState>;

/** Settings that belong to no node. */
export interface GlobalState {
  appMode: ConfigMode;
  activeOverarching: OverarchingPresetId;
  hardwareTier: HardwareTier;
  gameWarning: boolean;
  mic: string;
  phones: string;
  buffer: string;
}

/** The pins that take a wire in. */
export type InputPin = 'pin-in' | 'pin-in-main' | 'pin-in-anc';
/** The pins of a card. */
export type PinId = InputPin | 'pin-out';

/** One wire between two nodes. */
export interface GraphEdge {
  id: string;
  fromNode: NodeId;
  fromPin: PinId;
  toNode: NodeId;
  toPin: InputPin;
}

/** Place of a card on the canvas. */
export interface NodePosition {
  x: number;
  y: number;
}

/** The places of all cards. */
export type NodePositionMap = Record<NodeId, NodePosition>;

/** Which environment the app runs in, and which nodes it locks. */
export interface EnvironmentState {
  mode: string;
  label: string;
  implemented_only: boolean;
  implemented_nodes: string[];
  locked_nodes: string[];
}

/** What is monitored. */
export interface AuditionState {
  mode: AuditionMode;
  selected_node_ids: string[];
}

/** An audio device as the app lists it. */
export interface AudioDeviceItem {
  index: number;
  name: string;
  endpoint_id?: string;
  is_default?: boolean;
  is_virtual?: boolean;
  sample_rate?: number;
  host_api?: string;
  rates?: number[];
  default_input_latency_ms?: number | null;
  recommended_buffer_size?: number | null;
}

/** One filter that has failed, as an entry of `faulted_nodes` in GET /api/state. */
export interface FaultedNode {
  node_id?: string;
  bypassed?: boolean;
  consecutive_failures?: number;
  total_failures?: number;
  last_error?: string;
  active?: boolean;
}

/** A speech detector; mirrors VadBackendId in src/dsp_nodes/speech_gate/enums.py. */
export type VadBackendId = 'silero_onnx' | 'resonant_cnn' | 'heuristic';
/** What the speech gate does with the audio; mirrors GateOutputMode of the same file. */
export type SpeechGateMode = 'gate' | 'observe';
/** What the speech gate does without a detector; mirrors FailPolicy of the same file. */
export type SpeechGateFailPolicy = 'fail_open' | 'fail_closed';
/** A speech gate preset; mirrors SpeechGatePresetId of the same file. */
export type SpeechGatePresetId = 'conversation' | 'noisy_desk' | 'whisper_sensitive' | 'fast_ptt' | 'custom';

/** The settings of the speech gate whose values are one of a set. */
export interface SpeechGateNodeState extends NodeBaseState {
  preset?: SpeechGatePresetId;
  gateMode?: SpeechGateMode;
  failPolicy?: SpeechGateFailPolicy;
  backend?: VadBackendId;
}

/** The phase of the noise gate; mirrors GateState in src/dsp_nodes/gate/enums.py. */
export type GateState = 'CLOSED' | 'ATTACK' | 'OPEN' | 'HOLD' | 'RELEASE';

/** Which pins a card has. */
export type NodePinLayout = 'out' | 'in' | 'in-out' | 'two-in';

/** Decides the colour of the card header. */
export type NodeCategory = 'io' | 'dynamics' | 'echo' | 'filter' | 'ai';

/** Fixed facts about a node. */
export interface NodeMeta {
  id: NodeId;
  title: string;
  cardTitle: string;
  category: NodeCategory;
  pins: NodePinLayout;
  removable: boolean;
}
