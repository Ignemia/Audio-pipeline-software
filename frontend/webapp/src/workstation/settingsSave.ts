// Saving what belongs to no single node: the global settings, the card places, and everything at once.
import { API_PATHS } from '../constants/apiPaths';
import type { OverarchingPresetId } from '../constants/overarchingPresets';
import { TOAST_BRIEF_MS, TOAST_LONG_MS } from '../constants/toastConstants';
import type { ConfigMode, InputPortRole } from '../types/pipeline';
import { numOrNull, record } from './apiValues';
import { appFacts, isNodeLocked } from './appFacts';
import { tellChangeWarning } from './changeWarning';
import { connection } from './connection';
import { micDeviceIndex, micSystemOf } from './micDevices';
import type { PageValues } from './pageValues';
import { settingsLine } from './requestLine';
import { noteWholePage, type SaveAnswer, saveChange } from './savedChange';
import { isSaved, tellNotLive } from './savedNotLive';
import { tellChangeLost } from './saveFailure';
import { showToast } from './toast';
import { listening } from './wsAudition';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { activeNodes, globalState, graphEdges, nodePositions, nodeStates, toStoredNodeId, windowSize } from './wsState';

/** The global settings one request can change. */
export interface GlobalSyncPayload {
  buffer?: string | number;
  mic?: string;
  phones?: string;
  app_mode?: ConfigMode;
  active_overarching?: OverarchingPresetId;
  game_warning?: boolean;
  input_device_index?: number | null;
}

/** The values of a request under the names the page has for them. */
export function pageValuesOf(payload: GlobalSyncPayload): Partial<PageValues> {
  const values = {
    buffer: payload.buffer === undefined ? undefined : String(payload.buffer),
    mic: payload.mic,
    micSystem: typeof payload.input_device_index === 'number' ? micSystemOf(payload.input_device_index) : undefined,
    phones: payload.phones,
    appMode: payload.app_mode,
    activeOverarching: payload.active_overarching,
    gameWarning: payload.game_warning,
  };
  return Object.fromEntries(Object.entries(values).filter(([, value]) => value !== undefined));
}

/** Says that a change worked; gets the block size the app runs with now. */
type Confirm = (samples: number | null) => void;

/** Send global settings once, when it is their turn, and say what went wrong. */
export async function sendGlobalSettings(payload: GlobalSyncPayload, confirm: Confirm = () => {}): Promise<SaveAnswer> {
  if (!connection.online) return false;
  try {
    const { input_device_index: deviceIndex, ...body }: GlobalSyncPayload = payload;
    if (typeof deviceIndex === 'number' && !Number.isNaN(deviceIndex)) Object.assign(body, { input_device_index: deviceIndex });
    const res = await apiCall('PUT', API_PATHS.global, body);
    if (!isSuccess(res)) {
      showToast(`The setting was not saved. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    const samples = numOrNull(record(dataOf(res)?.engine_config).buffer_size);
    if (!tellChangeWarning(res)) confirm(samples);
    return samples === null || { buffer: String(samples) };
  } catch {
    return tellChangeLost();
  }
}

/** Say that the global settings are saved. */
export function saySettingsSaved(): void {
  showToast('Settings saved', 'success', TOAST_BRIEF_MS);
}

/** Say what was saved, or which block size a new microphone brought. */
function sayGlobalSaved(payload: GlobalSyncPayload, previousBuffer: string, samples: number | null): void {
  if (payload.buffer !== undefined || samples === null || String(samples) === previousBuffer) saySettingsSaved();
  else showToast(`Microphone switched. The buffer size is now ${samples} samples.`, 'success', TOAST_BRIEF_MS);
}

/** Say that a preset and everything else is saved. */
function sayPresetSaved(): void {
  showToast('Preset and settings saved', 'success', TOAST_BRIEF_MS);
}

/** Show global settings and save them after the changes before them; false when the app does not use them. */
export async function syncGlobalSettings(payload: GlobalSyncPayload, confirm: Confirm = () => {}): Promise<boolean> {
  return saveChange(pageValuesOf(payload), () => settingsLine(() => sendGlobalSettings(payload, confirm)));
}

/** Save global settings and say what was saved, or which block size a new microphone brought. */
export async function saveGlobalSettingsAndSay(payload: GlobalSyncPayload): Promise<boolean> {
  const previousBuffer = globalState.buffer;
  return syncGlobalSettings(payload, (samples) => sayGlobalSaved(payload, previousBuffer, samples));
}

/** The card places as the app saves them. */
function layoutPositionsPayload(): Record<string, { x: number; y: number }> {
  const out: Record<string, { x: number; y: number }> = {};
  for (const [nid, pos] of Object.entries(nodePositions)) out[toStoredNodeId(nid)] = { x: pos.x, y: pos.y };
  return out;
}

/** Save a part of the layout; a failure names it. */
export async function syncLayout(payload: Record<string, unknown>, name: string): Promise<boolean> {
  if (!connection.online || connection.isHydrating) return false;
  try {
    const res = await settingsLine(() => apiCall('PUT', API_PATHS.layout, payload));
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

/** The values of every node as the app saves them. */
function nodesPayload(): Record<string, unknown> {
  const nodes: Record<string, unknown> = {};
  for (const [nid, st] of Object.entries(nodeStates)) {
    const cleanParams: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(st)) {
      if (!['mode', 'bypassed', '_activePreset'].includes(k)) cleanParams[k] = v;
    }
    nodes[nid] = {
      enabled: !st.bypassed,
      bypassed: Boolean(st.bypassed),
      mode: st.mode || globalState.appMode,
      active_preset: st._activePreset || null,
      params: cleanParams,
    };
  }
  return nodes;
}

/** Everything the page shows, as the document the app saves. */
export function fullSettingsDocument(): Record<string, unknown> {
  const unlockedNodes = Array.from(activeNodes).filter((nid) => !isNodeLocked(nid));
  const edges = graphEdges.value
    .filter((edge) => !isNodeLocked(edge.fromNode) && !isNodeLocked(edge.toNode))
    .map((edge) => ({ source_id: edge.fromNode, target_id: edge.toNode, target_port: (edge.toPin === 'pin-in-anc' ? 'anc' : 'main') satisfies InputPortRole }));
  const { mode, selected_node_ids: heardIds } = listening.activeAudition;
  return {
    schema_version: appFacts.settingsSchemaVersion,
    global: {
      app_mode: globalState.appMode,
      active_overarching: globalState.activeOverarching,
      game_warning: globalState.gameWarning,
      input_device_name: globalState.mic,
      input_device_index: micDeviceIndex(globalState.mic, globalState.micSystem),
      monitor_device_name: globalState.phones,
      buffer_size: parseInt(globalState.buffer, 10),
    },
    nodes: nodesPayload(),
    // Without the selection the app would switch what is heard to Master Output.
    graph: { active_nodes: unlockedNodes, edges, audition: { mode, selected_node_ids: heardIds } },
    layout: { node_positions: layoutPositionsPayload() },
    ui: { window_width: windowSize.width, window_height: windowSize.height },
  };
}

/** Send everything the page shows at once; `confirm` says that all of it is saved and in use. */
export async function sendFullSettings(confirm: () => void = sayPresetSaved): Promise<SaveAnswer> {
  if (!connection.online) return false;
  try {
    const takenChanges = noteWholePage();
    const res = await apiCall('PUT', API_PATHS.settings, { settings: fullSettingsDocument() });
    if (!isSaved(res)) {
      showToast(`The settings were not saved. ${messageOf(res, REFUSED_TEXT)}`, 'error', TOAST_LONG_MS);
      return false;
    }
    if (!tellNotLive(res)) confirm();
    return takenChanges();
  } catch {
    return tellChangeLost();
  }
}
