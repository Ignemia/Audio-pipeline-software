// Saving what belongs to no single node: the global settings, the card places, and everything at once.
import { API_PATHS } from '../constants/apiPaths';
import { CUSTOM_PRESET_ID } from '../constants/overarchingPresets';
import { TOAST_BRIEF_MS, TOAST_LONG_MS } from '../constants/toastConstants';
import type { InputPortRole } from '../types/pipeline';
import { numOrNull, record } from './apiValues';
import { appFacts, isNodeLocked } from './appFacts';
import { tellChangeWarning } from './changeWarning';
import { connection } from './connection';
import { micDeviceIndex } from './micDevices';
import { savedNotLiveText } from './savedNotLive';
import { tellChangeLost } from './saveFailure';
import { showToast } from './toast';
import { listening } from './wsAudition';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { activeNodes, globalState, graphEdges, nodePositions, nodeStates, toDomNodeId, windowSize } from './wsState';
import { adoptBufferSize } from './wsTransport';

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

/** How a change of the global settings ended: in use and saved, in use only, or refused. */
type GlobalSaveEnd = 'saved' | 'onlyInUse' | 'refused';

/** Send global settings, take over the block size the app answers with, and say what went wrong. */
async function sendGlobalSettings(payload: GlobalSyncPayload): Promise<GlobalSaveEnd> {
  if (!connection.online) return 'refused';
  try {
    const { input_device_index: deviceIndex, ...body }: GlobalSyncPayload = payload;
    if (typeof deviceIndex === 'number' && !Number.isNaN(deviceIndex)) Object.assign(body, { input_device_index: deviceIndex });
    const res = await apiCall('PUT', API_PATHS.global, body);
    if (!isSuccess(res)) {
      showToast(`The setting was not saved. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return 'refused';
    }
    const serverBuf = numOrNull(record(dataOf(res)?.engine_config).buffer_size);
    if (serverBuf !== null) adoptBufferSize(serverBuf);
    return tellChangeWarning(res) ? 'onlyInUse' : 'saved';
  } catch {
    tellChangeLost();
    return 'refused';
  }
}

/** Save global settings; false when the app does not use them. */
export async function syncGlobalSettings(payload: GlobalSyncPayload): Promise<boolean> {
  return (await sendGlobalSettings(payload)) !== 'refused';
}

/** Save global settings and say what was saved, or which block size a new microphone brought. */
export async function saveGlobalSettingsAndSay(payload: GlobalSyncPayload): Promise<boolean> {
  const previousBuffer = globalState.buffer;
  const end = await sendGlobalSettings(payload);
  if (end !== 'saved') return end === 'onlyInUse'; // the reason is shown already
  if (payload.buffer === undefined && globalState.buffer !== previousBuffer) {
    showToast(`Microphone switched. The buffer size is now ${globalState.buffer} samples.`, 'success', TOAST_BRIEF_MS);
  } else {
    showToast('Settings saved', 'success', TOAST_BRIEF_MS);
  }
  return true;
}

/** A node was changed by hand: no application preset is in use any more. */
export function markPresetCustom(alsoSave: GlobalSyncPayload = {}): void {
  globalState.activeOverarching = CUSTOM_PRESET_ID;
  void syncGlobalSettings({ ...alsoSave, active_overarching: CUSTOM_PRESET_ID });
}

/** The card places as the app saves them. */
function layoutPositionsPayload(): Record<string, { x: number; y: number }> {
  const out: Record<string, { x: number; y: number }> = {};
  for (const [nid, pos] of Object.entries(nodePositions)) out[toDomNodeId(nid)] = { x: pos.x, y: pos.y };
  return out;
}

/** Save a part of the layout; a failure names it. */
export async function syncLayout(payload: Record<string, unknown>, name: string): Promise<boolean> {
  if (!connection.online || connection.isHydrating) return false;
  try {
    const res = await apiCall('PUT', API_PATHS.layout, payload);
    if (!isSuccess(res)) showToast(`The ${name} not saved. ${messageOf(res, REFUSED_TEXT)}`, 'error');
    return isSuccess(res);
  } catch (err) {
    showToast(`The ${name} not saved. ${failureText(err)}`, 'error');
    return false;
  }
}

/** Save where the cards are now. */
export async function saveCardPlaces(): Promise<boolean> {
  return syncLayout({ node_positions: layoutPositionsPayload() }, 'card places were');
}

/** Save the whole page's settings at once. */
export async function syncFullSettingsSnapshot(): Promise<boolean> {
  if (!connection.online) return false;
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
      .map((e) => ({ source_id: e.fromNode, target_id: e.toNode, target_port: (e.toPin === 'pin-in-anc' ? 'anc' : 'main') satisfies InputPortRole }));
    const { mode, selected_node_ids: heardIds } = listening.activeAudition;
    const docPayload = {
      schema_version: appFacts.settingsSchemaVersion,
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
      // Without the selection the app would switch what is heard to Master Output.
      graph: { active_nodes: unlockedNodes, edges, audition: { mode, selected_node_ids: heardIds } },
      layout: { node_positions: layoutPositionsPayload() },
      ui: { window_width: windowSize.width, window_height: windowSize.height },
    };
    const res = await apiCall('PUT', API_PATHS.settings, { settings: docPayload });
    if (!isSuccess(res)) {
      showToast(savedNotLiveText(res) ?? `The settings were not saved. ${messageOf(res, REFUSED_TEXT)}`, 'error', TOAST_LONG_MS);
      return false;
    }
    showToast('Preset and settings saved', 'success', TOAST_BRIEF_MS);
    return true;
  } catch {
    return tellChangeLost();
  }
}
