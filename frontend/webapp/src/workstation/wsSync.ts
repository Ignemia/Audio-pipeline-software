// Persistence calls: global, layout and full snapshot sync, graph edges, node settings,
// debounced live preview, loopback switching and gate room calibration.
import { ref } from 'vue';
import { GateUiConstants } from '../constants/dspUiConstants';
import { CUSTOM_PRESET_ID } from '../constants/overarchingPresets';
import { DEFAULT_SPEAKER_ID } from '../constants/pipelineDefaults';
import { APP_NOT_RUNNING_TOAST, NO_ANSWER_PREVIEW_TOAST, NO_ANSWER_TOAST, TOAST_BRIEF_MS, TOAST_LONG_MS } from '../constants/toastConstants';
import type { GraphEdge, NodeBaseState, NodeId } from '../types/pipeline';
import { createThrottle } from './eqThrottle';
import { parseResponse, type EqResponse } from './eqView';
import { restoreUnlessSaved } from './savedChange';
import { onGraphTopologyChanged } from './wsAudition';
import { applyHydratedSettings, micDeviceIndex, showToast } from './wsBridge';
import { refillSettings } from './settingsSession';
import { isAncEdge } from './wireGeometry';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';
import { refreshOutputRouting } from './wsOutputRouting';
import { closeReplacedNodePopup } from './wsPopup';
import {
  activeNodes,
  bridge,
  deepCopy,
  globalState,
  graphEdges,
  isNodeLocked,
  nodePositions,
  nodeStates,
  popup,
  toDomNodeId,
  ui,
  windowSize,
} from './wsState';
import { player, syncPlayerFlag } from './wsTransport';

export const PREVIEW_DEBOUNCE_MS = 50;
let previewTimerId: number | null = null;
const previewSerials = new Map<NodeId, number>(); // a newer slider preview replaces a waiting one

/** The backend's drawn and actual equalizer lines for the settings last sent. */
export const eqResponse = ref<EqResponse | null>(null);
/** True while there are no lines because the backend did not send them. */
export const eqResponseFailed = ref(false);
export const EQ_DRAG_INTERVAL_MS = 40;

/** Say that a save got no answer, so the change is lost. */
function tellChangeLost(): false {
  showToast(NO_ANSWER_TOAST, 'error', TOAST_LONG_MS);
  return false;
}

/** Say that a preview got no answer; the message about a lost change stays. */
function tellPreviewUnanswered(): false {
  if (ui.toast.visible && ui.toast.message === NO_ANSWER_TOAST) return false;
  showToast(NO_ANSWER_PREVIEW_TOAST, 'error', TOAST_LONG_MS);
  return false;
}

/** Take the lines of a reply; the last good ones stay when it has none. */
function takeEqResponse(data: Record<string, unknown> | null): void {
  const parsed = parseResponse(data?.response);
  if (parsed) eqResponse.value = parsed;
  eqResponseFailed.value = eqResponse.value === null;
}

let eqResponseSerial = 0;

/** Fetch the lines for a newly opened equalizer popup. */
export async function refreshEqResponse(): Promise<void> {
  const serial = ++eqResponseSerial;
  eqResponse.value = null;
  eqResponseFailed.value = false;
  if (!bridge.online) return;
  let data: Record<string, unknown> | null = null;
  try {
    const res = await apiCall('GET', '/api/nodes/eq');
    if (res.ok) data = dataOf(res);
  } catch {
    data = null; // the plot then shows the points and says that the curve is missing
  }
  if (serial !== eqResponseSerial) return;
  if (!eqResponse.value) takeEqResponse(data);
}

/** The global settings one request can change. */
export interface GlobalSyncPayload {
  buffer?: string | number;
  mic?: string;
  phones?: string;
  app_mode?: string;
  active_overarching?: string;
  hardware_tier?: string;
  game_warning?: boolean;
  input_device_index?: number | null;
}

/** Save global settings and take over the block size the app answers with. */
export async function syncGlobalSettings(payload: GlobalSyncPayload): Promise<boolean> {
  if (!bridge.online) return false;
  try {
    const { input_device_index: deviceIndex, ...body }: GlobalSyncPayload = payload;
    if (typeof deviceIndex === 'number' && !Number.isNaN(deviceIndex)) Object.assign(body, { input_device_index: deviceIndex });
    const res = await apiCall('PUT', '/api/global', body);
    if (!res.ok || !isSuccess(res)) {
      showToast(`Audio config error: ${messageOf(res, 'undefined')}`, 'error');
      return false;
    }
    const data = dataOf(res);
    const engineCfg = data && (data.engine_config as Record<string, unknown> | undefined);
    const serverBuf =
      engineCfg && typeof engineCfg.buffer_size === 'number' && Number.isFinite(engineCfg.buffer_size)
        ? engineCfg.buffer_size
        : null;
    if (serverBuf !== null) {
      globalState.buffer = String(serverBuf);
      player.setEngineBufferSize(serverBuf);
    }
    return true;
  } catch {
    return tellChangeLost();
  }
}

/** Save global settings and say what was saved, or which block size a new microphone brought. */
export async function saveGlobalSettingsAndSay(payload: GlobalSyncPayload): Promise<boolean> {
  const previousBuffer = globalState.buffer;
  if (!(await syncGlobalSettings(payload))) return false;
  if (payload.buffer === undefined && globalState.buffer !== previousBuffer) {
    showToast(`Microphone switched · buffer auto-set to ${globalState.buffer} samples`, 'success', TOAST_BRIEF_MS);
  } else {
    showToast(payload.buffer ? `Settings saved (${payload.buffer} samples)` : 'Global settings saved', 'success', TOAST_BRIEF_MS);
  }
  return true;
}

/** A node was changed by hand: no application preset is in use any more. */
export function markPresetCustom(alsoSave: GlobalSyncPayload = {}): void {
  globalState.activeOverarching = CUSTOM_PRESET_ID;
  void syncGlobalSettings({ ...alsoSave, active_overarching: CUSTOM_PRESET_ID });
}

/** The card places as the app saves them. */
export function layoutPositionsPayload(): Record<string, { x: number; y: number }> {
  const out: Record<string, { x: number; y: number }> = {};
  for (const [nid, pos] of Object.entries(nodePositions)) out[toDomNodeId(nid)] = { x: pos.x, y: pos.y };
  return out;
}

/** Save card places or window size. */
export async function syncLayout(payload: Record<string, unknown>): Promise<boolean> {
  if (!bridge.online || bridge.isHydrating) return false;
  try {
    const res = await apiCall('PUT', '/api/layout', payload);
    return res.ok;
  } catch {
    return false;
  }
}

/** The wires as the app takes them. */
function edgesPayload(edges: GraphEdge[]): Array<Record<string, unknown>> {
  return edges.map((e) => ({
    id: e.id,
    fromNode: toDomNodeId(e.fromNode),
    fromPin: e.fromPin,
    toNode: toDomNodeId(e.toNode),
    toPin: e.toPin,
    ...(isAncEdge(e) ? { isAnc: true } : {}),
  }));
}

/** Save the whole page's settings at once. */
export async function syncFullSettingsSnapshot(): Promise<boolean> {
  if (!bridge.online) return false;
  try {
    const nodesPayload: Record<string, unknown> = {};
    for (const [nid, st] of Object.entries(nodeStates)) {
      const cleanParams: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(st)) {
        if (!['mode', 'bypassed', '_activePreset'].includes(k)) cleanParams[k] = v;
      }
      nodesPayload[nid] = {
        enabled: !st.bypassed,
        bypassed: Boolean(st.bypassed),
        mode: st.mode || globalState.appMode,
        active_preset: st._activePreset || null,
        params: cleanParams,
      };
    }
    const unlockedNodes = Array.from(activeNodes).filter((nid) => !isNodeLocked(nid));
    const edges = graphEdges.value
      .filter((e) => !isNodeLocked(e.fromNode) && !isNodeLocked(e.toNode))
      .map((e) => ({ source_id: e.fromNode, target_id: e.toNode, target_port: e.toPin === 'pin-in-anc' ? 'anc' : 'main' }));
    const docPayload = {
      schema_version: bridge.settingsSchemaVersion,
      global: {
        app_mode: globalState.appMode,
        active_overarching: globalState.activeOverarching,
        hardware_tier: globalState.hardwareTier,
        game_warning: globalState.gameWarning,
        input_device_name: globalState.mic,
        input_device_index: micDeviceIndex(globalState.mic),
        monitor_device_name: globalState.phones,
        buffer_size: parseInt(globalState.buffer, 10),
      },
      nodes: nodesPayload,
      graph: { active_nodes: unlockedNodes, edges },
      layout: { node_positions: layoutPositionsPayload() },
      ui: { window_width: windowSize.width, window_height: windowSize.height },
    };
    const res = await apiCall('PUT', '/api/settings', { settings: docPayload });
    if (!res.ok || !isSuccess(res)) {
      showToast(`Settings sync error: ${messageOf(res, 'Invalid settings')}`, 'error');
      return false;
    }
    showToast(`Preset & settings saved (${globalState.buffer} samples)`, 'success', TOAST_BRIEF_MS);
    return true;
  } catch {
    return tellChangeLost();
  }
}

/** Put the app back to its factory settings and show them. */
export async function resetAllSettings(): Promise<boolean> {
  if (!bridge.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'reset the settings'), 'error');
    return false;
  }
  try {
    const res = await apiCall('POST', '/api/settings/reset', {});
    const data = dataOf(res);
    if (!res.ok || !isSuccess(res) || !data) {
      showToast(`Reset error: ${messageOf(res, 'Unable to reset')}`, 'error');
      return false;
    }
    if (player.isPlaying()) await player.stop();
    bridge.monitorEnabled = false;
    syncPlayerFlag();
    closeReplacedNodePopup();
    applyHydratedSettings(data.settings as Record<string, unknown>, (data.settings_status as Record<string, unknown>) || null);
    const hyd = data.hydration as Record<string, unknown> | undefined;
    if (hyd && typeof hyd.buffer_size === 'number' && Number.isFinite(hyd.buffer_size)) {
      globalState.buffer = String(hyd.buffer_size);
      player.setEngineBufferSize(hyd.buffer_size);
    }
    await refreshOutputRouting(); // reset closes the virtual-input stream and the server monitor
    refillSettings();
    showToast('↺ Settings reset to factory defaults', 'success', TOAST_BRIEF_MS);
    return true;
  } catch (err) {
    showToast(`Reset failed: ${err instanceof Error ? err.message : String(err)}`, 'error');
    return false;
  }
}

/** Send the wiring; a refused one is taken back. */
export async function syncGraphEdges(
  previousEdges: GraphEdge[],
  previousActiveNodes: NodeId[] | null = null,
): Promise<boolean> {
  onGraphTopologyChanged();
  if (!bridge.online) return false;
  /** Send the wiring once. */
  const send = async (): Promise<boolean> => {
    try {
      const res = await apiCall('POST', '/api/graph/edges', {
        edges: edgesPayload(graphEdges.value),
        active_nodes: Array.from(activeNodes),
      });
      if (res.ok && isSuccess(res)) return true;
      showToast(`Graph rejected: ${messageOf(res, 'Cycle detected')}`, 'error');
      return false;
    } catch {
      return tellChangeLost();
    }
  };
  return restoreUnlessSaved(send, () => {
    graphEdges.value = previousEdges;
    if (previousActiveNodes) {
      activeNodes.clear();
      for (const nodeId of previousActiveNodes) activeNodes.add(nodeId);
    }
    onGraphTopologyChanged();
  });
}

/** Send the values of one node. */
async function putNodeParams(nodeId: NodeId, body: Record<string, unknown>): Promise<boolean> {
  try {
    const res = await apiCall('PUT', `/api/nodes/${encodeURIComponent(nodeId)}`, body);
    if (!res.ok) {
      showToast(`Node error: ${messageOf(res, 'Invalid parameter')}`, 'error');
      return false;
    }
    if (nodeId === 'eq') takeEqResponse(dataOf(res));
    return true;
  } catch {
    return body.preview ? tellPreviewUnanswered() : tellChangeLost();
  }
}

const nodeSends = new Map<NodeId, Promise<boolean>>();

/**
 * Send the node state as it is now. Updates of one node go out one after another in call order,
 * so a slow reply can never put an older state on top of a newer one (KD-051).
 * isSuperseded is asked right before sending; true skips the request.
 */
export function syncNodeParams(
  nodeId: NodeId,
  stateObj: NodeBaseState,
  isPreview = false,
  isSuperseded: () => boolean = () => false
): Promise<boolean> {
  if (!bridge.online) return Promise.resolve(false);
  const body = deepCopy<Record<string, unknown>>({
    bypassed: Boolean(stateObj.bypassed),
    mode: stateObj.mode || 'basic',
    active_preset: stateObj._activePreset || null,
    preview: Boolean(isPreview),
    params: stateObj,
  });
  const previous = nodeSends.get(nodeId) ?? Promise.resolve(true);
  const send = previous.then(() => (isSuperseded() ? true : putNodeParams(nodeId, body)));
  nodeSends.set(nodeId, send);
  return send;
}

/** Send a value that is still being changed; a newer one of the same node takes its place. */
function sendPreview(nodeId: NodeId, snapshot: NodeBaseState): void {
  const serial = (previewSerials.get(nodeId) ?? 0) + 1;
  previewSerials.set(nodeId, serial);
  void syncNodeParams(nodeId, snapshot, true, () => previewSerials.get(nodeId) !== serial);
}

// The equalizer is throttled, not debounced, so the sound follows a drag (EQ-U3).
const eqThrottle = createThrottle<NodeBaseState>(
  (snapshot) => sendPreview('eq', snapshot),
  EQ_DRAG_INTERVAL_MS,
  {
    /** The time the throttle counts in. */
    now: () => performance.now(),
    /** The timer of the throttle. */
    schedule: (run, delayMs) => void window.setTimeout(run, delayMs),
  }
);

/** Drop the previews that still wait. */
export function cancelNodePreview(): boolean {
  if (previewTimerId) window.clearTimeout(previewTimerId);
  previewTimerId = null;
  eqThrottle.cancel();
  for (const [nodeId, serial] of previewSerials) {
    previewSerials.set(nodeId, serial + 1);
  }
  return true;
}

/** Send the waiting equalizer value now, for example at the end of a drag. */
export function flushNodePreview(): void {
  eqThrottle.flush();
}

/** Let the app play a value that is still being changed. */
export function scheduleNodePreview(nodeId: NodeId | null, stateObj: NodeBaseState | null): boolean {
  if (!bridge.online || !nodeId || !stateObj) return false;
  const snapshot = deepCopy(stateObj);
  if (nodeId === 'eq') {
    eqThrottle.push(snapshot);
    return true;
  }
  cancelNodePreview();
  previewTimerId = window.setTimeout(() => {
    previewTimerId = null;
    sendPreview(nodeId, snapshot);
  }, PREVIEW_DEBOUNCE_MS);
  return true;
}

/** Choose the speaker the echo canceller listens to. */
export async function syncLoopbackDevice(deviceId: string, enabled = true): Promise<boolean> {
  if (!bridge.online) return false;
  try {
    const res = await apiCall('POST', '/api/audio/loopback', { device_id: deviceId || DEFAULT_SPEAKER_ID, enabled: Boolean(enabled) });
    if (!res.ok) {
      showToast(`Loopback error: ${messageOf(res, 'Unable to switch playback reference')}`, 'error');
      return false;
    }
    return true;
  } catch {
    return tellChangeLost();
  }
}

/** Measure the room and take the gate levels the app finds. */
export async function calibrateGateRoomFloor(): Promise<boolean> {
  if (!bridge.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'calibrate the room'), 'error');
    return false;
  }
  bridge.calibrating = true;
  try {
    const res = await apiCall('POST', '/api/nodes/gate/calibrate', { duration_ms: GateUiConstants.CALIBRATION_MS });
    if (!res.ok) {
      showToast('Failed to start room calibration.', 'error');
      return false;
    }
    const waitMs = GateUiConstants.CALIBRATION_MS + GateUiConstants.CALIBRATION_MARGIN_MS;
    await new Promise((resolve) => window.setTimeout(resolve, waitMs));
    const getRes = await apiCall('GET', '/api/nodes/gate');
    const data = dataOf(getRes);
    const params = data && (data.params as Record<string, unknown> | undefined);
    if (getRes.ok && params && typeof params.thresh === 'number') {
      const gate = nodeStates.gate;
      gate.thresh = params.thresh;
      gate.closeThresh = typeof params.closeThresh === 'number' ? params.closeThresh : Math.max(GateUiConstants.MIN_THRESH_DB, params.thresh - GateUiConstants.BASIC_HYSTERESIS_DB);
      if (popup.nodeType === 'gate' && popup.tempState) {
        popup.tempState.thresh = gate.thresh;
        popup.tempState.closeThresh = gate.closeThresh;
      }
      showToast(`Room calibrated: Open ${Number(gate.thresh).toFixed(1)} dB / Close ${Number(gate.closeThresh).toFixed(1)} dB`, 'plain');
    }
    return true;
  } catch {
    showToast('Room calibration request failed.', 'error');
    return false;
  } finally {
    bridge.calibrating = false;
  }
}
