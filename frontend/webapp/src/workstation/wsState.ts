// Shared reactive state: node settings, global settings, active nodes, graph edges and
// positions, the popup working copy and the bridge fields.
import { reactive, ref } from 'vue';
import { compareHash } from '../constants/appTabs';
import {
  DEFAULT_CHAIN,
  SETTINGS_SCHEMA_FALLBACK_VERSION,
  WIN_BOUNDS,
  createDefaultGlobalState,
  createDefaultGraphEdges,
  createDefaultNodePositions,
  createDefaultNodeStates,
} from '../constants/pipelineDefaults';
import type {
  AudioDeviceItem,
  AuditionMode,
  ConfigMode,
  EnvironmentState,
  GraphEdge,
  NodeBaseState,
  NodeId,
  NodePositionMap,
} from '../types/pipeline';

/** What is monitored: the mode and its nodes. */
export interface AuditionSelection {
  mode: AuditionMode;
  selected_node_ids: string[];
  label?: string;
}

/** How a toast looks; 'plain' has no colour of its own. */
export type ToastVariant = 'plain' | 'success' | 'error';

/** A link shown inside a toast. */
export interface ToastLink {
  href: string;
  text: string;
}

export const nodeStates = reactive(createDefaultNodeStates());
export const globalState = reactive(createDefaultGlobalState());
export const nodePositions = reactive<NodePositionMap>(createDefaultNodePositions());
export const activeNodes = reactive<Set<NodeId>>(new Set<NodeId>(DEFAULT_CHAIN));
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
  // The highlighted card: set by popup open and by a server 'solo' audition, cleared on popup close.
  selectedNodeId: null as string | null,
  dropupOpen: false,
  globalOpen: false,
  importReportOpen: false,
  importReport: null as Record<string, unknown> | null,
  help: null as { key: string; anchor: { left: number; top: number; bottom: number } } | null,
  toast: { visible: false, message: '', variant: 'plain' as ToastVariant, link: null as ToastLink | null },
  storagePath: 'Not connected',
});

export const bridge = reactive({
  online: false,
  isHydrating: false,
  monitorEnabled: false,
  playerPlaying: false,
  isRecording: false,
  recStartEpochMs: 0,
  recLabel: '',
  recCount: 0,
  isOffline: true, // until the first packet of the app
  offlineText: 'Offline',
  outputPeakDb: null as number | null,
  dspTimeUs: null as number | null, // what the filters need for one block
  voiceDelayMs: 0, // total delay; 0 while it is not known
  latestTelemetry: null as Record<string, unknown> | null,
  telemetryAtMs: 0, // performance.now() of the newest packet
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

export const reviewHref = ref(compareHash());

export { ALL_CANVAS_NODES, CANONICAL_MAIN_CHAIN } from '../constants/pipelineDefaults';

/** The element id of a node. */
export function toDomNodeId(canonicalId: string): string {
  if (!canonicalId) return '';
  if (canonicalId.startsWith('node-')) return canonicalId;
  return `node-${canonicalId.replace(/_/g, '-')}`;
}

/** The node of an element id. */
export function fromDomNodeId(domId: string): NodeId {
  const stripped = domId.startsWith('node-') ? domId.slice(5) : domId;
  return stripped.replace(/-/g, '_') as NodeId;
}

/** True when the node is on the canvas. */
export function isNodeActive(type: NodeId): boolean {
  return activeNodes.has(type);
}

/** True when this environment locks the node. */
export function isNodeLocked(nodeId: string): boolean {
  const locked = bridge.environment?.locked_nodes;
  return Array.isArray(locked) && locked.includes(nodeId);
}

/** Take a microphone over, for the settings and for the Mic Input node. */
export function adoptMicrophone(name: string): void {
  globalState.mic = name;
  nodeStates.input.dev = name;
}

/** A copy that shares nothing with the value. */
export function deepCopy<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}
