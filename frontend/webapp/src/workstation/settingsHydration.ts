// Filling the page with the settings the app has saved.
import { isOverarchingPresetId } from '../constants/overarchingPresets';
import type { MonitorTarget } from '../types/outputRouting';
import { HARDWARE_TIERS } from '../types/pipeline';
import type { AudioDeviceItem, EnvironmentState, GraphEdge, HardwareTier, InputPortRole, NodeId } from '../types/pipeline';
import { list, numOrNull, record, recordOrNull, text } from './apiValues';
import { pickDefaultInputDevice } from './micOptions';
import { showWindowSize } from './windowLayout';
import { syncAuditionStateFromServer } from './wsAudition';
import {
  activeNodes,
  adoptMicrophone,
  ALL_CANVAS_NODES,
  bridge,
  deepCopy,
  fromDomNodeId,
  globalState,
  graphEdges,
  isNodeLocked,
  nodePositions,
  nodeStates,
  popup,
  ui,
} from './wsState';
import { adoptBufferSize } from './wsTransport';

/** Take over the environment and drop locked nodes from the monitor. */
export function applyEnvironmentState(env: EnvironmentState | null | undefined): boolean {
  if (!env || typeof env !== 'object') return false;
  bridge.environment = env;
  for (const nid of Array.from(bridge.generalMonitorIds)) {
    if (isNodeLocked(nid)) bridge.generalMonitorIds.delete(nid);
  }
  return true;
}

/** Take the saved microphone, also while it is not connected; without a saved name the one that is in use. */
function resolveHydratedMic(savedGlobal: Record<string, unknown>, engineInputIndex: number | null = null): void {
  const devices = bridge.inputDevices;
  const savedName = text(savedGlobal.input_device_name).trim();
  if (savedName) {
    const listed = devices.find((device) => device.name.toLowerCase() === savedName.toLowerCase());
    adoptMicrophone(listed?.name ?? savedName);
    return;
  }
  /** The microphone with this number; undefined when it is not listed. */
  const byIndex = (index: number | null): AudioDeviceItem | undefined => devices.find((device) => device.index === index);
  const used = byIndex(numOrNull(savedGlobal.input_device_index)) ?? byIndex(engineInputIndex) ?? pickDefaultInputDevice(devices);
  if (used) adoptMicrophone(used.name);
}

/** Take the values that belong to no node. */
function takeGlobals(saved: Record<string, unknown>): void {
  if (saved.app_mode === 'adv' || saved.app_mode === 'basic') {
    globalState.appMode = saved.app_mode;
    if (popup.nodeType === null) popup.configMode = saved.app_mode; // an open dialog stays on its tab
  }
  if (isOverarchingPresetId(saved.active_overarching)) globalState.activeOverarching = saved.active_overarching;
  if ((HARDWARE_TIERS as readonly unknown[]).includes(saved.hardware_tier)) {
    globalState.hardwareTier = saved.hardware_tier as HardwareTier;
  }
  if (typeof saved.game_warning === 'boolean') globalState.gameWarning = saved.game_warning;
  if (saved.buffer_size) adoptBufferSize(Number(saved.buffer_size));
  // For a monitor of the app an empty name is a choice: its default device.
  const isServerMonitor = saved.monitor_output_target === ('hardware' satisfies MonitorTarget);
  const monitorName = saved.monitor_device_name;
  if (typeof monitorName === 'string' && (monitorName || isServerMonitor)) globalState.phones = monitorName;
}

/** Take the values, the detail level and the preset name of every node. */
function takeNodes(nodes: Record<string, unknown>): void {
  for (const [nid, raw] of Object.entries(nodes)) {
    const saved = recordOrNull(raw);
    if (!saved) continue;
    const key = nid as NodeId;
    if (!nodeStates[key]) nodeStates[key] = { bypassed: false };
    Object.assign(nodeStates[key], deepCopy(record(saved.params)));
    nodeStates[key].mode = saved.mode === 'adv' ? 'adv' : 'basic';
    nodeStates[key].bypassed = Boolean(saved.bypassed);
    if (saved.active_preset) nodeStates[key]._activePreset = String(saved.active_preset);
    else delete nodeStates[key]._activePreset;
  }
}

/** Take the cards on the canvas and the wires between them. */
function takeGraph(graph: Record<string, unknown>): void {
  if (Array.isArray(graph.active_nodes) && graph.active_nodes.length > 0) {
    activeNodes.clear();
    for (const nid of graph.active_nodes as NodeId[]) activeNodes.add(nid);
  }
  if (!Array.isArray(graph.edges)) return;
  graphEdges.value = list(graph.edges).map((edge, idx): GraphEdge => {
    const toNode = fromDomNodeId(text(edge.target_id));
    let toPin: GraphEdge['toPin'] = 'pin-in';
    if (toNode === 'anc_filter') toPin = edge.target_port === ('anc' satisfies InputPortRole) ? 'pin-in-anc' : 'pin-in-main';
    return { id: `hydrated_e_${idx + 1}`, fromNode: fromDomNodeId(text(edge.source_id)), fromPin: 'pin-out', toNode, toPin };
  });
}

/** Take the places of the cards. */
function takeLayout(layout: Record<string, unknown>): void {
  for (const [domId, raw] of Object.entries(record(layout.node_positions))) {
    const x = numOrNull(record(raw).x);
    const y = numOrNull(record(raw).y);
    const nid = fromDomNodeId(domId);
    if (x !== null && y !== null && ALL_CANVAS_NODES.includes(nid)) nodePositions[nid] = { x, y };
  }
}

/** Take the size of the window. */
function takeWindow(saved: Record<string, unknown>): void {
  const width = numOrNull(saved.window_width);
  const height = numOrNull(saved.window_height);
  if (width !== null && height !== null) showWindowSize(width, height);
}

/** What the app says besides the saved document. */
export interface HydrationExtras {
  status: Record<string, unknown> | null;
  engineInputIndex?: number | null;
  /** What is heard now; without it the saved selection counts. */
  audition?: Record<string, unknown>;
}

/**
 * Take the saved settings over into the page. The caller sends the browser monitor to its device
 * afterwards, once the output routing is known too: a monitor of the app needs no device here.
 */
export function applyHydratedSettings(settings: Record<string, unknown> | null, extras: HydrationExtras): boolean {
  if (!settings || typeof settings !== 'object') return false;
  if (Number.isInteger(settings.schema_version) && Number(settings.schema_version) > 0) {
    bridge.settingsSchemaVersion = Number(settings.schema_version);
  }
  bridge.isHydrating = true;
  try {
    const graph = record(settings.graph);
    takeGlobals(record(settings.global));
    takeNodes(record(settings.nodes));
    resolveHydratedMic(record(settings.global), extras.engineInputIndex);
    takeGraph(graph);
    takeLayout(record(settings.layout));
    takeWindow(record(settings.ui));
    syncAuditionStateFromServer(extras.audition ?? record(graph.audition));
    ui.storagePath = text(extras.status?.storage_location, ui.storagePath);
    return true;
  } finally {
    bridge.isHydrating = false;
  }
}
