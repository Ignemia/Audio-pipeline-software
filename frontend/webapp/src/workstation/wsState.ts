// Shared reactive state: node settings, global settings, active nodes, graph edges and
// positions, the open dialog's working copy.
import { reactive, ref } from 'vue';
import { compareHash } from '../constants/appTabs';
import type { HelpKey } from '../constants/clarifications';
import type { ImportReport } from './importReportView';
import {
  DEFAULT_CHAIN,
  WIN_BOUNDS,
  createDefaultGlobalState,
  createDefaultGraphEdges,
  createDefaultNodePositions,
  createDefaultNodeStates,
} from '../constants/pipelineDefaults';
import type {
  ConfigMode,
  GraphEdge,
  NodeBaseState,
  NodeId,
  NodePositionMap,
} from '../types/pipeline';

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

/** Draw the open dialog's body anew: it was opened or filled again. A choice must not, or its button loses the focus. */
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
  delayListOpen: false,
  healthOpen: false,
  importReport: null as ImportReport | null,
  help: null as { key: HelpKey; anchor: { left: number; top: number; bottom: number } } | null,
  toast: { visible: false, message: '', variant: 'plain' as ToastVariant, link: null as ToastLink | null },
  storagePath: 'Not connected',
});

export const reviewHref = ref(compareHash());

export { ALL_CANVAS_NODES, CANONICAL_MAIN_CHAIN } from '../constants/pipelineDefaults';

/** The name of a node in the saved layout and in saved edges, such as "node-speech-gate". */
export function toStoredNodeId(canonicalId: string): string {
  if (!canonicalId) return '';
  if (canonicalId.startsWith('node-')) return canonicalId;
  return `node-${canonicalId.replace(/_/g, '-')}`;
}

/** The element id of a node's card. */
export function nodeElementId(id: NodeId): string {
  return `ra-${toStoredNodeId(id)}`;
}

/** The node of a saved name. */
export function fromStoredNodeId(storedId: string): NodeId {
  const stripped = storedId.startsWith('node-') ? storedId.slice(5) : storedId;
  return stripped.replace(/-/g, '_') as NodeId;
}

/** True when the node is on the canvas. */
export function isNodeActive(type: NodeId): boolean {
  return activeNodes.has(type);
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
