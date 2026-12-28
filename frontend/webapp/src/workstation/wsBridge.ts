// Bridge core: boot, hydration, devices, toast, environment, telemetry and DSP health polling.
import { DSP_HEALTH_POLL_MS, TELEMETRY_POLL_MS } from '../constants/pollingConstants';
import { DspHealthUiConstants } from '../constants/dspUiConstants';
import { isOverarchingPresetId } from '../constants/overarchingPresets';
import { TOAST_DEFAULT_MS, TOAST_MIC_LOST_MS } from '../constants/toastConstants';
import type { EngineStatus } from '../types/engineStatus';
import { HARDWARE_TIERS } from '../types/pipeline';
import type { AudioDeviceItem, ConfigMode, EnvironmentState, GraphEdge, HardwareTier, NodeId } from '../types/pipeline';
import { pickDefaultInputDevice } from './micOptions';
import { list, num, numOrNull, record, recordOrNull, text } from './apiValues';
import { fetchDenoiseStatus } from './denoiseApi';
import { syncAuditionStateFromServer } from './wsAudition';
import { refillSettings } from './settingsSession';
import { TelemetryStreamClient } from './telemetryStreamClient';
import { showWindowSize } from './windowLayout';
import { apiCall, dataOf, isSuccess } from './wsHttp';
import { applyMonitorOutput, initMonitorOutputWatcher } from './wsMonitorOutput';
import { refreshOutputRouting } from './wsOutputRouting';
import { refillNodePopup } from './wsPopup';
import {
  activeNodes,
  adoptMicrophone,
  isNodeLocked,
  ALL_CANVAS_NODES,
  bridge,
  deepCopy,
  fromDomNodeId,
  globalState,
  graphEdges,
  nodePositions,
  nodeStates,
  popup,
  ui,
  type ToastLink,
  type ToastVariant,
} from './wsState';
import { adoptBufferSize, player, syncPlayerFlag } from './wsTransport';

let serverInstance: number | null = null;

let toastTimerId: number | null = null;
let telemetryTimerId: number | null = null;
let healthTimerId: number | null = null;
let lastEngineStatus: EngineStatus | '' = ''; // KD-017: toast when the mic is lost and when it comes back
const ENGINE_INPUT_LOST: EngineStatus = 'INPUT_LOST';
let stopDeviceWatch: (() => void) | null = null;
const telemetryStream = new TelemetryStreamClient();
let pendingPacket: Record<string, unknown> | null = null;
let packetFrameId: number | null = null;

/** Show a short message. */
export function showToast(message: string, variant: ToastVariant = 'plain', durationMs = TOAST_DEFAULT_MS, link: ToastLink | null = null): boolean {
  ui.toast.message = String(message);
  ui.toast.variant = variant;
  ui.toast.link = link;
  ui.toast.visible = true;
  if (toastTimerId) window.clearTimeout(toastTimerId);
  toastTimerId = window.setTimeout(() => {
    ui.toast.visible = false;
  }, durationMs);
  return true;
}

/** Say in the status bar that there is no app. */
export function setOfflineBadge(label: string): boolean {
  bridge.isOffline = true;
  bridge.offlineText = label;
  return true;
}

/** Take over the environment and drop locked nodes from the monitor. */
export function applyEnvironmentState(env: EnvironmentState | null | undefined): boolean {
  if (!env || typeof env !== 'object') return false;
  bridge.environment = env;
  for (const nid of Array.from(bridge.generalMonitorIds)) {
    if (isNodeLocked(nid)) bridge.generalMonitorIds.delete(nid);
  }
  return true;
}

/** The app's number of a microphone; null when it is not listed. */
export function micDeviceIndex(name: string): number | null {
  const dev = bridge.inputDevices.find((device) => device.name === name);
  return dev ? dev.index : null;
}

/** The block size that suits a microphone; null when the app names none. */
export function micRecommendedBufferSize(name: string): number | null {
  const dev = bridge.inputDevices.find((device) => device.name === name);
  const rec = num(dev?.recommended_buffer_size);
  return rec > 0 ? rec : null;
}

/** The delay of a microphone itself; null when the app names none. */
export function micDefaultLatencyMs(name: string): number | null {
  const dev = bridge.inputDevices.find((device) => device.name === name);
  const lat = num(dev?.default_input_latency_ms);
  return lat > 0 ? lat : null;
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
        if (toNode === 'anc_filter') toPin = edge.target_port === 'anc' ? 'pin-in-anc' : 'pin-in-main';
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
  try {
    const res = await apiCall('GET', '/api/devices');
    const data = dataOf(res);
    if (!isSuccess(res) || !data) return false;
    bridge.playbackOutputs = Array.isArray(data.playback_outputs) ? (data.playback_outputs as AudioDeviceItem[]) : [];
    const inputs = Array.isArray(data.inputs) ? (data.inputs as AudioDeviceItem[]) : [];
    bridge.inputDevices = inputs;
    if (inputs.length === 0) return false;
    const active = pickDefaultInputDevice(inputs);
    if (!active) return false;
    adoptMicrophone(active.name);
    return true;
  } catch {
    return false;
  }
}

/** Keep the health report of the filters. */
export function applyDspHealth(health: unknown, errors: unknown): boolean {
  bridge.latestDspHealth = recordOrNull(health);
  bridge.latestDspErrors = recordOrNull(errors);
  return true;
}

/** Read everything the app holds now. */
export async function loadInitialState(): Promise<boolean> {
  try {
    const res = await apiCall('GET', '/api/state');
    const data = dataOf(res);
    if (!isSuccess(res) || !data) return false;
    serverInstance = numOrNull(data.instance) ?? serverInstance;
    const cfg = record(data.engine_config);
    if (cfg.buffer_size) adoptBufferSize(Number(cfg.buffer_size));
    bridge.monitorEnabled = Boolean(cfg.monitor_enabled);
    if (!bridge.monitorEnabled && player.isPlaying()) await player.stop();
    if (data.environment) applyEnvironmentState(data.environment as EnvironmentState);
    if (data.settings) {
      applyHydratedSettings(record(data.settings), recordOrNull(data.settings_status), numOrNull(cfg.input_device_index));
    }
    if (cfg.buffer_size) adoptBufferSize(Number(cfg.buffer_size));
    const aud = record(data.audition);
    if (Array.isArray(aud.selected_node_ids)) syncAuditionStateFromServer(aud);
    if (data.environment) applyEnvironmentState(data.environment as EnvironmentState);
    bridge.isRecording = Boolean(data.is_recording);
    bridge.voiceDelayMs = num(data.voice_delay_ms);
    applyDspHealth(data[DspHealthUiConstants.HEALTH_KEY], data[DspHealthUiConstants.ERRORS_KEY]);
    syncPlayerFlag();
    return true;
  } catch {
    return false;
  }
}

/** Read how many takes there are. */
export async function refreshRecordingCount(): Promise<number> {
  try {
    const res = await apiCall('GET', '/api/recordings');
    const data = dataOf(res);
    const count = data ? Number(data.count || 0) : 0;
    bridge.recCount = count;
    return count;
  } catch {
    return 0;
  }
}

/** Say when the microphone stream stops and when it is back. */
function noteEngineStatus(raw: unknown): boolean {
  const status = text(raw) as EngineStatus | '';
  if (status === ENGINE_INPUT_LOST && lastEngineStatus !== ENGINE_INPUT_LOST) {
    showToast('🎙️ Microphone stream stopped. Reconnecting…', 'error', TOAST_MIC_LOST_MS);
  } else if (status === 'RUNNING' && lastEngineStatus === ENGINE_INPUT_LOST) {
    showToast('🎙️ Microphone reconnected', 'success');
  }
  lastEngineStatus = status;
  return true;
}

/** "Don't warn me again" can be pressed in the game-start window; a stale page must not undo it. */
function noteGameWarning(settings: unknown): boolean {
  const enabled = record(record(settings).global).game_warning;
  if (typeof enabled === 'boolean') globalState.gameWarning = enabled;
  return typeof enabled === 'boolean';
}

/** Remembers the server's process id; true when it changed, which means the app restarted. */
function noteServerInstance(raw: unknown): boolean {
  if (typeof raw !== 'number') return false;
  const restarted = serverInstance !== null && serverInstance !== raw;
  serverInstance = raw;
  return restarted;
}

/** After a restart (new denoise model): show the new process's settings, not our old ones. */
async function reloadAfterRestart(): Promise<boolean> {
  bridge.isHydrating = true;
  try {
    await loadDevices();
    await refreshOutputRouting();
    if (await loadInitialState()) refillNodePopup();
    refillSettings(true); // after a restart the user's unsaved changes still wait
    void fetchDenoiseStatus();
    showToast('The app restarted', 'success');
    return true;
  } finally {
    bridge.isHydrating = false;
  }
}

/** What a health poll carries besides the health itself. */
async function applyHealthPoll(data: Record<string, unknown>): Promise<boolean> {
  noteEngineStatus(data.engine_status);
  noteGameWarning(data.settings);
  bridge.voiceDelayMs = num(data.voice_delay_ms);
  return noteServerInstance(data.instance) ? reloadAfterRestart() : false;
}

/** Without an answer the last delay is no longer known to be true; it is typed into OBS. */
function forgetVoiceDelay(): boolean {
  bridge.voiceDelayMs = 0;
  return false;
}

/** The regular poll of the app's state: health, microphone, delay, game warning and restarts. */
export async function pollServerState(): Promise<boolean> {
  if (!bridge.online) return false;
  try {
    const res = await apiCall('GET', '/api/state');
    const data = dataOf(res);
    if (!res.ok || !isSuccess(res) || !data) return forgetVoiceDelay();
    await applyHealthPoll(data);
    return applyDspHealth(data[DspHealthUiConstants.HEALTH_KEY], data[DspHealthUiConstants.ERRORS_KEY]);
  } catch {
    return forgetVoiceDelay();
  }
}

/** Show one packet of live values. */
export function applyTelemetryPacket(packet: Record<string, unknown>): boolean {
  bridge.latestTelemetry = packet;
  bridge.telemetryAtMs = performance.now();
  bridge.isOffline = false;
  bridge.outputPeakDb = num(packet.output_peak_dbfs, -120.0);
  bridge.dspTimeUs = num(packet.total_dsp_us);
  return true;
}

/** Ask once for the live values. */
async function pollTelemetry(): Promise<boolean> {
  try {
    const res = await apiCall('GET', '/api/telemetry/snapshot');
    const packet = dataOf(res);
    if (!res.ok || !isSuccess(res) || !packet) return false;
    return applyTelemetryPacket(packet);
  } catch {
    return false;
  }
}

/** Ask for the live values regularly. */
export function startTelemetryPolling(): boolean {
  if (telemetryTimerId) return true;
  telemetryTimerId = window.setInterval(() => void pollTelemetry(), TELEMETRY_POLL_MS);
  void pollTelemetry();
  return true;
}

/** Stop asking. */
export function stopTelemetryPolling(): boolean {
  if (telemetryTimerId) window.clearInterval(telemetryTimerId);
  telemetryTimerId = null;
  return true;
}

/**
 * Stream packets arrive at 30 Hz; render at most once per animation frame so Vue never queues stale
 * frames.
 */
function onStreamPacket(packet: Record<string, unknown>): boolean {
  stopTelemetryPolling();
  pendingPacket = packet;
  if (packetFrameId !== null) return true;
  packetFrameId = window.requestAnimationFrame(() => {
    packetFrameId = null;
    if (pendingPacket !== null) applyTelemetryPacket(pendingPacket);
    pendingPacket = null;
  });
  return true;
}

/** Receive live values by stream, or by asking where that does not work. */
function startTelemetryTransport(): boolean {
  stopTelemetryPolling();
  if (!telemetryStream.start(onStreamPacket, () => void startTelemetryPolling())) return startTelemetryPolling();
  return true;
}

/** Connect to the app and load its state. */
export async function initBridge(): Promise<boolean> {
  bridge.isHydrating = true;
  try {
    const res = await apiCall('GET', '/api/health');
    if (!res.ok || !isSuccess(res)) throw new Error('Backend unhealthy');
    bridge.online = true;
    if (!stopDeviceWatch) stopDeviceWatch = initMonitorOutputWatcher();
    await loadDevices();
    await refreshOutputRouting(); // before state: a server monitor skips browser sink routing
    await loadInitialState();
    void fetchDenoiseStatus(); // the node card shows what really runs
    await refreshRecordingCount();
    startTelemetryTransport();
    if (healthTimerId) window.clearInterval(healthTimerId);
    healthTimerId = window.setInterval(() => void pollServerState(), DSP_HEALTH_POLL_MS);
    return true;
  } catch {
    bridge.online = false;
    setOfflineBadge('Offline');
    applyDspHealth(null, null);
    return false;
  } finally {
    bridge.isHydrating = false;
  }
}

/** Stop all polls, streams and watchers. */
export function disposeBridge(): boolean {
  telemetryStream.stop();
  stopTelemetryPolling();
  if (packetFrameId !== null) window.cancelAnimationFrame(packetFrameId);
  packetFrameId = null;
  pendingPacket = null;
  if (healthTimerId) window.clearInterval(healthTimerId);
  healthTimerId = null;
  if (stopDeviceWatch) stopDeviceWatch();
  stopDeviceWatch = null;
  return true;
}
