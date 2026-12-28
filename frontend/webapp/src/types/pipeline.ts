export type ConfigMode = 'basic' | 'adv';
export const HARDWARE_TIERS = ['budget', 'mid', 'high'] as const;
export type HardwareTier = (typeof HARDWARE_TIERS)[number];
export type VoiceActivityState = 'SILENT' | 'ONSET_DEBOUNCE' | 'ACTIVE' | 'HANGOVER';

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

export interface NodeBaseState {
  mode?: ConfigMode;
  bypassed: boolean;
  _activePreset?: string | null;
  [key: string]: unknown;
}

export type NodeStateMap = Record<NodeId, NodeBaseState>;

export interface GlobalState {
  appMode: ConfigMode;
  activeOverarching: string;
  hardwareTier: HardwareTier;
  gameWarning: boolean;
  mic: string;
  inputDeviceIndex: number | null;
  phones: string;
  buffer: string;
}

export interface GraphEdge {
  id: string;
  fromNode: NodeId;
  fromPin: string;
  toNode: NodeId;
  toPin: 'pin-in' | 'pin-in-main' | 'pin-in-anc';
  isAnc: boolean;
}

export interface NodePosition {
  x: number;
  y: number;
}

export type NodePositionMap = Record<NodeId, NodePosition>;

export interface EnvironmentState {
  mode: string;
  label: string;
  implemented_only: boolean;
  implemented_nodes: string[];
  locked_nodes: string[];
}

export interface AuditionState {
  mode: string;
  selected_node_ids: string[];
}

export interface AudioDeviceItem {
  index: number;
  name: string;
  id?: string | number;
  endpoint_id?: string;
  is_default?: boolean;
  is_virtual?: boolean;
  channels?: number;
  sample_rate?: number;
  is_loopback?: boolean;
  backend?: string;
  host_api?: string;
  rates?: number[];
  supported_rates?: number[];
  default_input_latency_ms?: number | null;
  recommended_buffer_size?: number | null;
}

export interface DspHealthState {
  degraded: boolean;
  consecutive_errors: number;
  bypassed_nodes: string[];
  failing_nodes: Record<string, { count?: number; last_error?: string }>;
  faulted_nodes: string[];
  total_failures: number;
}

export type NodePinLayout = 'out' | 'in' | 'in-out' | 'two-in';

/** Decides the colour of the card header. */
export type NodeCategory = 'io' | 'dynamics' | 'echo' | 'filter' | 'ai';

export interface NodeMeta {
  id: NodeId;
  title: string;
  cardTitle: string;
  category: NodeCategory;
  pins: NodePinLayout;
  removable: boolean;
}

export interface SettingsImportReport {
  summary: string;
  notes: string[];
  groups: Array<{ label: string; items: string[] }>;
}
