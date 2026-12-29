/** Level of detail of the settings. */
import type { OverarchingPresetId } from '../constants/overarchingPresets';

export type ConfigMode = 'basic' | 'adv';
/** The ways of hearing; mirrors AuditionMode of the app. */
export const AUDITION_MODES = ['output', 'input', 'solo', 'multi'] as const;
export type AuditionMode = (typeof AUDITION_MODES)[number];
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
  id?: string | number;
  endpoint_id?: string;
  is_default?: boolean;
  is_virtual?: boolean;
  sample_rate?: number;
  host_api?: string;
  rates?: number[];
  default_input_latency_ms?: number | null;
  recommended_buffer_size?: number | null;
}

/** Which filters failed, as the app reports it. */
export interface DspHealthState {
  degraded: boolean;
  consecutive_errors: number;
  bypassed_nodes: string[];
  failing_nodes: Record<string, { count?: number; last_error?: string }>;
  faulted_nodes: string[];
  total_failures: number;
}

/** A speech detector; mirrors VadBackendId in src/dsp_nodes/speech_gate/enums.py. */
export type VadBackendId = 'silero_onnx' | 'resonant_cnn' | 'heuristic';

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

/** What an import of settings did. */
export interface SettingsImportReport {
  summary: string;
  notes: string[];
  groups: Array<{ label: string; items: string[] }>;
}
