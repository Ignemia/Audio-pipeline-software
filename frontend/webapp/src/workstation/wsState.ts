// Reactive singletons mirroring the legacy mockup.js globals (nodeStates, globalState,
// activeNodes, graphEdges, nodePositions, popup working copy) plus the bridge fields.
import { reactive, ref } from 'vue';
import {
  SETTINGS_SCHEMA_FALLBACK_VERSION,
  WIN_BOUNDS,
  createDefaultGlobalState,
  createDefaultGraphEdges,
  createDefaultNodePositions,
  createDefaultNodeStates,
} from '../constants/pipelineDefaults';
import type {
  AudioDeviceItem,
  ConfigMode,
  EnvironmentState,
  GraphEdge,
  NodeBaseState,
  NodeId,
  NodePositionMap,
} from '../types/pipeline';

export interface AuditionSelection {
  mode: string;
  selected_node_ids: string[];
  label?: string;
}

export interface ToastLink {
  href: string;
  text: string;
}

export const nodeStates = reactive(createDefaultNodeStates());
export const globalState = reactive(createDefaultGlobalState());
export const nodePositions = reactive<NodePositionMap>(createDefaultNodePositions());
export const activeNodes = reactive<Set<NodeId>>(
  new Set<NodeId>(['input', 'gate', 'aec', 'denoise', 'hpf', 'speech_gate', 'eq', 'limiter', 'comp', 'output'])
);
export const graphEdges = ref<GraphEdge[]>(createDefaultGraphEdges());

export const windowSize = reactive({ width: WIN_BOUNDS.DEFAULT_W as number, height: WIN_BOUNDS.DEFAULT_H as number });

export const popup = reactive<{
  nodeType: NodeId | null;
  tempState: NodeBaseState | null;
  snapshot: NodeBaseState | null;
  configMode: ConfigMode;
  renderKey: number;
}>({ nodeType: null, tempState: null, snapshot: null, configMode: 'basic', renderKey: 0 });

export const ui = reactive({
  justDraggedNode: false,
  // Legacy '.audio-node.selected': set by popup open and by a server 'solo' audition, cleared on popup close.
  selectedNodeId: null as string | null,
  dropupOpen: false,
  globalOpen: false,
  importReportOpen: false,
  importReport: null as Record<string, unknown> | null,
  help: null as { key: string; top: number; left: number } | null,
  toast: { visible: false, message: '', variant: '', link: null as ToastLink | null },
  storagePath: 'Not connected (Mockup Mode)',
});

export const bridge = reactive({
  online: false,
  isHydrating: false,
  monitorEnabled: false,
  playerPlaying: false,
  wasMonitorBeforeRec: false,
  isRecording: false,
  recStartEpochMs: 0,
  recLabel: '',
  recCount: 0,
  latestRecordingId: null as string | null,
  backendDot: 'dot-offline',
  telemetryText: 'Offline',
  latestTelemetry: null as Record<string, unknown> | null,
  latestDspHealth: null as Record<string, unknown> | null,
  latestDspErrors: null as Record<string, unknown> | null,
  inputDevices: [] as AudioDeviceItem[],
  playbackOutputs: [] as AudioDeviceItem[],
  settingsSchemaVersion: SETTINGS_SCHEMA_FALLBACK_VERSION as number,
  environment: {
    mode: 'full_workstation',
    label: 'Full Workstation',
    implemented_only: false,
    implemented_nodes: [],
    locked_nodes: [],
  } as EnvironmentState,
  generalMonitorCustom: false,
  generalMonitorIds: new Set<string>(),
  keepAecOnMonitor: true,
  activeAudition: { mode: 'output', selected_node_ids: ['output'] } as AuditionSelection,
  auditionPillText: 'Master Output',
  auditionRequestSeq: 0,
  burstPlaying: false,
  calibrating: false,
});

export const reviewHref = ref('review.html');

export const ALL_CANVAS_NODES: readonly NodeId[] = [
  'input', 'anc_input', 'anc_filter', 'aec', 'gate', 'speech_gate', 'denoise', 'hpf', 'comp', 'eq', 'limiter', 'output',
];

export const CANONICAL_MAIN_CHAIN: readonly NodeId[] = [
  'input', 'anc_filter', 'gate', 'aec', 'denoise', 'hpf', 'speech_gate', 'eq', 'limiter', 'comp', 'output',
];

export function toDomNodeId(canonicalId: string): string {
  if (!canonicalId) return '';
  if (canonicalId.startsWith('node-')) return canonicalId;
  return `node-${canonicalId.replace(/_/g, '-')}`;
}

export function fromDomNodeId(domId: string): NodeId {
  const stripped = domId.startsWith('node-') ? domId.slice(5) : domId;
  return stripped.replace(/-/g, '_') as NodeId;
}

export function isNodeActive(type: NodeId): boolean {
  return activeNodes.has(type);
}

export function isNodeLocked(nodeId: string): boolean {
  const env = bridge.environment;
  if (!env || !env.implemented_only) return false;
  return Array.isArray(env.locked_nodes) && env.locked_nodes.includes(nodeId);
}

export function deepCopy<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}
