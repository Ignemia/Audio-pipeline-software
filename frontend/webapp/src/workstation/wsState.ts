// Shared reactive state: node settings, global settings, active nodes, graph edges and
// positions, the popup working copy and the bridge fields.
import { reactive, ref } from 'vue';
import { compareHash } from '../constants/appTabs';
import type { HelpKey } from '../constants/clarifications';
import { MASTER_AUDITION } from '../constants/auditionConstants';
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
  AuditionState,
  AudioDeviceItem,
  ConfigMode,
  EnvironmentState,
  GraphEdge,
  NodeBaseState,
  NodeId,
  NodePositionMap,
} from '../types/pipeline';
import type { DspHealthSummary } from './dspHealthSummary';
import type { TelemetryPacket } from './telemetryPacket';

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

/** Draw the open dialog's body again, for values its controls keep a copy of. */
export function redrawPopup(): void {
  popup.renderKey += 1;
}

export const ui = reactive({
  justDraggedNode: false,
  // The highlighted card: set by popup open and by a server 'solo' audition, cleared on popup close.
  selectedNodeId: null as string | null,
  dropupOpen: false,
  hasSettingsDraft: false,
  importReportOpen: false,
  importReport: null as Record<string, unknown> | null,
  help: null as { key: HelpKey; anchor: { left: number; top: number; bottom: number } } | null,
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
  isOffline: true, // until the first answer or packet of the app, and again while it does not answer
  outputPeakDb: null as number | null,
  dspTimeUs: null as number | null, // what the filters need for one block
  voiceDelayMs: 0, // total delay; 0 while it is not known
  latestTelemetry: null as TelemetryPacket | null,
  telemetryAtMs: 0, // performance.now() of the newest packet
  dspHealth: null as DspHealthSummary | null,
  inputDevices: [] as AudioDeviceItem[],
  playbackOutputs: [] as AudioDeviceItem[],
  playbackProblem: '', // why the speakers could not be listed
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
  activeAudition: MASTER_AUDITION as AuditionState,
  auditionGuarded: false, // the echo canceller guards the node that is heard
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
