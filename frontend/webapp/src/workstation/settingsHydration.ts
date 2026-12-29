// Filling the page with the settings the app has saved.
import type { AudioDeviceItem, AuditionState, EnvironmentState, GraphEdge, NodeId } from '../types/pipeline';
import { takeEnvironment, takeSchemaVersion } from './appFacts';
import { audioDevices } from './audioDevices';
import { setHydrating } from './connection';
import { noteWiringReplaced } from './graphSave';
import { pickDefaultInputDevice } from './micOptions';
import { forgetOpenChanges } from './savedChange';
import type { SavedEdge, SavedGlobals, SavedNode, SettingsDocument } from './settingsDocument';
import { showWindowSize } from './windowLayout';
import { hasSameWires } from './wiringChange';
import { adoptSavedAudition, dropLockedNodes } from './wsAudition';
import {
  activeNodes,
  adoptMicrophone,
  ALL_CANVAS_NODES,
  deepCopy,
  fromStoredNodeId,
  globalState,
  graphEdges,
  nodePositions,
  nodeStates,
  popup,
  ui,
} from './wsState';
import { adoptBufferSize } from './wsTransport';

/** Take over the environment and drop locked nodes from the monitor. */
export function applyEnvironmentState(env: EnvironmentState | null | undefined): boolean {
  if (!env || typeof env !== 'object') return false;
  takeEnvironment(env);
  dropLockedNodes();
  return true;
}

/** Take the saved microphone, also while it is not connected; without a saved name the one that is in use. */
function resolveHydratedMic(saved: SavedGlobals, engineMicIndex: number | null): void {
  const devices = audioDevices.inputDevices;
  if (saved.micName) {
    const listed = devices.find((device) => device.name.toLowerCase() === saved.micName.toLowerCase());
    adoptMicrophone(listed?.name ?? saved.micName);
    globalState.micSystem = saved.micSystem;
    return;
  }
  /** The microphone with this number; undefined when it is not listed. */
  const byIndex = (index: number | null): AudioDeviceItem | undefined => devices.find((device) => device.index === index);
  const used = byIndex(saved.micIndex) ?? byIndex(engineMicIndex) ?? pickDefaultInputDevice(devices);
  if (!used) return;
  adoptMicrophone(used.name);
  globalState.micSystem = used.host_api ?? '';
}

/** Take the values that belong to no node. */
function takeGlobals(saved: SavedGlobals): void {
  if (saved.appMode) {
    globalState.appMode = saved.appMode;
    if (popup.nodeType === null) popup.configMode = saved.appMode; // an open dialog stays on its tab
  }
  if (saved.activeOverarching) globalState.activeOverarching = saved.activeOverarching;
  if (saved.gameWarning !== null) globalState.gameWarning = saved.gameWarning;
  if (saved.bufferSize !== null) adoptBufferSize(saved.bufferSize);
  if (saved.monitorName !== null) globalState.phones = saved.monitorName; // empty: the default output
}

/** Take the values, the detail level and the preset name of every node. */
function takeNodes(nodes: Record<string, SavedNode>): void {
  for (const [nid, saved] of Object.entries(nodes)) {
    const key = nid as NodeId;
    if (!nodeStates[key]) nodeStates[key] = { bypassed: false };
    Object.assign(nodeStates[key], deepCopy(saved.params));
    nodeStates[key].mode = saved.mode;
    nodeStates[key].bypassed = saved.isBypassed;
    if (saved.activePreset) nodeStates[key]._activePreset = saved.activePreset;
    else delete nodeStates[key]._activePreset;
  }
}

/** Take the cards on the canvas and the wires between them. */
function takeGraph(nodeIds: string[], edges: SavedEdge[] | null): void {
  if (nodeIds.length > 0) {
    activeNodes.clear();
    for (const nid of nodeIds) activeNodes.add(nid as NodeId);
  }
  if (!edges) return;
  const wires = edges.map((edge, idx): GraphEdge => {
    const toNode = fromStoredNodeId(edge.targetId);
    let toPin: GraphEdge['toPin'] = 'pin-in';
    if (toNode === 'anc_filter') toPin = edge.isIntoAncPin ? 'pin-in-anc' : 'pin-in-main';
    return { id: `hydrated_e_${idx + 1}`, fromNode: fromStoredNodeId(edge.sourceId), fromPin: 'pin-out', toNode, toPin };
  });
  noteWiringReplaced();
  if (!hasSameWires(wires, graphEdges.value)) graphEdges.value = wires; // else an open menu keeps its wire
}

/** Take the places of the cards. */
function takePositions(positions: SettingsDocument['positions']): void {
  for (const [domId, position] of Object.entries(positions)) {
    const nid = fromStoredNodeId(domId);
    if (ALL_CANVAS_NODES.includes(nid)) nodePositions[nid] = position;
  }
}

/** What the app says besides the saved document. */
export interface HydrationExtras {
  storagePath?: string | null;
  engineMicIndex?: number | null;
  /** What is heard now; it may be the node of a dialog instead of the saved selection. */
  audition?: AuditionState | null;
}

/**
 * Take the saved settings over into the page. The caller sends the browser monitor to its device
 * afterwards, once the output routing is known too: a monitor of the app needs no device here.
 */
export function applyHydratedSettings(settings: SettingsDocument | null, extras: HydrationExtras = {}): boolean {
  if (!settings) return false;
  if (settings.schemaVersion !== null) takeSchemaVersion(settings.schemaVersion);
  setHydrating(true);
  forgetOpenChanges();
  try {
    takeGlobals(settings.globals);
    takeNodes(settings.nodes);
    resolveHydratedMic(settings.globals, extras.engineMicIndex ?? null);
    takeGraph(settings.activeNodes, settings.edges);
    takePositions(settings.positions);
    if (settings.windowSize) showWindowSize(settings.windowSize.width, settings.windowSize.height);
    adoptSavedAudition(settings.audition, extras.audition ?? null);
    ui.storagePath = extras.storagePath ?? ui.storagePath;
    return true;
  } finally {
    setHydrating(false);
  }
}
