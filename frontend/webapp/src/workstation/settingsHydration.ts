// Filling the page with the settings the app has saved.
import { isOverarchingPresetId } from '../constants/overarchingPresets';
import { HARDWARE_TIERS } from '../types/pipeline';
import type { AudioDeviceItem, ConfigMode, EnvironmentState, GraphEdge, HardwareTier, InputPortRole, NodeId } from '../types/pipeline';
import { list, numOrNull, record, recordOrNull, text } from './apiValues';
import { pickDefaultInputDevice } from './micOptions';
import { showWindowSize } from './windowLayout';
import { syncAuditionStateFromServer } from './wsAudition';
import { applyMonitorOutput } from './wsMonitorOutput';
import { loadServerDevices } from './wsOutputRouting';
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

/** Find the saved microphone in the list, or take the default one. */
function resolveHydratedMic(savedGlobal: Record<string, unknown>, engineInputIndex: number | null = null): void {
  const devices = bridge.inputDevices;
  if (devices.length === 0) return;
  const targetName = text(savedGlobal.input_device_name).trim().toLowerCase();
  const targetIdx = numOrNull(savedGlobal.input_device_index);
  let match: AudioDeviceItem | undefined;
  if (targetName) match = devices.find((device) => device.name.toLowerCase() === targetName);
  if (!match && !targetName && targetIdx !== null) match = devices.find((device) => device.index === targetIdx);
  if (!match && !targetName && engineInputIndex !== null) match = devices.find((device) => device.index === engineInputIndex);
  if (!match) match = pickDefaultInputDevice(devices);
  if (!match) return;
  adoptMicrophone(match.name);
}

/** Take the saved settings over into the page. */
export function applyHydratedSettings(
  settings: Record<string, unknown> | null,
  status: Record<string, unknown> | null,
  engineInputIndex: number | null = null,
): boolean {
  if (!settings || typeof settings !== 'object') return false;
  if (Number.isInteger(settings.schema_version) && Number(settings.schema_version) > 0) {
    bridge.settingsSchemaVersion = Number(settings.schema_version);
  }
  bridge.isHydrating = true;
  try {
    const savedGlobal = record(settings.global);
    if (savedGlobal.app_mode === 'adv' || savedGlobal.app_mode === 'basic') {
      globalState.appMode = savedGlobal.app_mode as ConfigMode;
      if (popup.nodeType === null) popup.configMode = savedGlobal.app_mode as ConfigMode; // an open dialog stays on its tab
    }
    if (isOverarchingPresetId(savedGlobal.active_overarching)) globalState.activeOverarching = savedGlobal.active_overarching;
    if ((HARDWARE_TIERS as readonly unknown[]).includes(savedGlobal.hardware_tier)) {
      globalState.hardwareTier = savedGlobal.hardware_tier as HardwareTier;
    }
    if (typeof savedGlobal.game_warning === 'boolean') globalState.gameWarning = savedGlobal.game_warning;
    if (savedGlobal.buffer_size) adoptBufferSize(Number(savedGlobal.buffer_size));
    if (typeof savedGlobal.monitor_device_name === 'string' && savedGlobal.monitor_device_name) globalState.phones = savedGlobal.monitor_device_name;
    void applyMonitorOutput(globalState.phones);

    for (const [nid, raw] of Object.entries(record(settings.nodes))) {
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
    resolveHydratedMic(savedGlobal, engineInputIndex);

    const graphSec = record(settings.graph);
    if (Array.isArray(graphSec.active_nodes) && graphSec.active_nodes.length > 0) {
      activeNodes.clear();
      for (const nid of graphSec.active_nodes as NodeId[]) activeNodes.add(nid);
    }
    if (Array.isArray(graphSec.edges)) {
      graphEdges.value = list(graphSec.edges).map((edge, idx): GraphEdge => {
        const toNode = fromDomNodeId(text(edge.target_id));
        let toPin: GraphEdge['toPin'] = 'pin-in';
        if (toNode === 'anc_filter') toPin = edge.target_port === ('anc' satisfies InputPortRole) ? 'pin-in-anc' : 'pin-in-main';
        return { id: `hydrated_e_${idx + 1}`, fromNode: fromDomNodeId(text(edge.source_id)), fromPin: 'pin-out', toNode, toPin };
      });
    }

    for (const [domId, raw] of Object.entries(record(record(settings.layout).node_positions))) {
      const x = numOrNull(record(raw).x);
      const y = numOrNull(record(raw).y);
      const nid = fromDomNodeId(domId);
      if (x !== null && y !== null && ALL_CANVAS_NODES.includes(nid)) nodePositions[nid] = { x, y };
    }

    const uiSec = record(settings.ui);
    const width = numOrNull(uiSec.window_width);
    const height = numOrNull(uiSec.window_height);
    if (width !== null && height !== null) showWindowSize(width, height);

    const aud = record(graphSec.audition);
    if (Array.isArray(aud.selected_node_ids)) syncAuditionStateFromServer(aud);

    ui.storagePath = text(status?.storage_location, ui.storagePath);
    return true;
  } finally {
    bridge.isHydrating = false;
  }
}

/** Read the devices and pick a microphone. */
export async function loadDevices(): Promise<boolean> {
  if (!(await loadServerDevices())) return false;
  const active = pickDefaultInputDevice(bridge.inputDevices);
  if (!active) return false;
  adoptMicrophone(active.name);
  return true;
}
