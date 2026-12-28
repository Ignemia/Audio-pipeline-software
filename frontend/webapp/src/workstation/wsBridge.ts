// Bridge core: boot, hydration, devices, toast, environment, telemetry and DSP health polling.
import { DSP_HEALTH_POLL_MS, TELEMETRY_POLL_MS } from '../constants/pollingConstants';
import { DspHealthUiConstants } from '../constants/dspUiConstants';
import { TOAST_DEFAULT_MS, TOAST_MIC_LOST_MS } from '../constants/toastConstants';
import type { EngineStatus } from '../types/engineStatus';
import { HARDWARE_TIERS } from '../types/pipeline';
import type { AudioDeviceItem, ConfigMode, EnvironmentState, GraphEdge, HardwareTier, NodeId } from '../types/pipeline';
import { pickDefaultInputDevice } from './micOptions';
import { withMinusSign } from './minusSign';
import { fetchDenoiseStatus } from './denoiseApi';
import { NO_VALUE, voiceDelayText } from './statsView';
import { syncAuditionStateFromServer } from './wsAudition';
import { refillSettings } from './settingsSession';
import { TelemetryStreamClient } from './telemetryStreamClient';
import { setWindowSize } from './wsGraph';
import { apiCall, dataOf, isSuccess } from './wsHttp';
import { applyMonitorOutput, initMonitorOutputWatcher } from './wsMonitorOutput';
import { refreshOutputRouting } from './wsOutputRouting';
import { refillNodePopup } from './wsPopup';
import {
  activeNodes,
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
import { player, syncPlayerFlag } from './wsTransport';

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
  const rec = dev?.recommended_buffer_size;
  return typeof rec === 'number' && Number.isFinite(rec) && rec > 0 ? rec : null;
}

/** The delay of a microphone itself; null when the app names none. */
export function micDefaultLatencyMs(name: string): number | null {
  const dev = bridge.inputDevices.find((device) => device.name === name);
  const lat = dev?.default_input_latency_ms;
  return typeof lat === 'number' && Number.isFinite(lat) && lat > 0 ? lat : null;
}

/** Find the saved microphone in the list, or take the default one. */
function resolveHydratedMic(savedGlobal: Record<string, unknown>, engineInputIndex: number | null = null): void {
  const devices = bridge.inputDevices;
  if (devices.length === 0) return;
  const targetName = typeof savedGlobal.input_device_name === 'string' ? savedGlobal.input_device_name.trim().toLowerCase() : '';
  const targetIdx = typeof savedGlobal.input_device_index === 'number' ? savedGlobal.input_device_index : null;
  let match: AudioDeviceItem | undefined;
  if (targetName) match = devices.find((device) => device.name.toLowerCase() === targetName);
  if (!match && !targetName && targetIdx !== null) match = devices.find((device) => device.index === targetIdx);
  if (!match && !targetName && engineInputIndex !== null) match = devices.find((device) => device.index === engineInputIndex);
  if (!match) match = pickDefaultInputDevice(devices);
  if (!match) return;
  globalState.mic = match.name;
  nodeStates.input.dev = match.name;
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
    const savedGlobal = (settings.global as Record<string, unknown>) || {};
    if (savedGlobal.app_mode === 'adv' || savedGlobal.app_mode === 'basic') {
      globalState.appMode = savedGlobal.app_mode as ConfigMode;
      if (popup.nodeType === null) popup.configMode = savedGlobal.app_mode as ConfigMode; // an open dialog stays on its tab
    }
    if (typeof savedGlobal.active_overarching === 'string' && savedGlobal.active_overarching) globalState.activeOverarching = savedGlobal.active_overarching;
    if ((HARDWARE_TIERS as readonly unknown[]).includes(savedGlobal.hardware_tier)) {
      globalState.hardwareTier = savedGlobal.hardware_tier as HardwareTier;
    }
    if (typeof savedGlobal.game_warning === 'boolean') globalState.gameWarning = savedGlobal.game_warning;
    if (savedGlobal.buffer_size) {
      globalState.buffer = String(savedGlobal.buffer_size);
      player.setEngineBufferSize(Number(savedGlobal.buffer_size));
    }
    if (typeof savedGlobal.monitor_device_name === 'string' && savedGlobal.monitor_device_name) globalState.phones = savedGlobal.monitor_device_name;
    void applyMonitorOutput(globalState.phones);

    const savedNodes = (settings.nodes as Record<string, Record<string, unknown>>) || {};
    for (const [nid, saved] of Object.entries(savedNodes)) {
      if (!saved || typeof saved !== 'object') continue;
      const key = nid as NodeId;
      if (!nodeStates[key]) nodeStates[key] = { bypassed: false };
      if (saved.params && typeof saved.params === 'object') Object.assign(nodeStates[key], deepCopy(saved.params));
      nodeStates[key].mode = saved.mode === 'adv' ? 'adv' : 'basic';
      nodeStates[key].bypassed = Boolean(saved.bypassed);
      if (saved.active_preset) nodeStates[key]._activePreset = String(saved.active_preset);
      else delete nodeStates[key]._activePreset;
    }
    resolveHydratedMic(savedGlobal, engineInputIndex);

    const graphSec = (settings.graph as Record<string, unknown>) || {};
    if (Array.isArray(graphSec.active_nodes) && graphSec.active_nodes.length > 0) {
      activeNodes.clear();
      for (const nid of graphSec.active_nodes as NodeId[]) activeNodes.add(nid);
    }
    if (Array.isArray(graphSec.edges)) {
      graphEdges.value = (graphSec.edges as Array<Record<string, string>>).map((edge, idx): GraphEdge => {
        const toNode = fromDomNodeId(edge.target_id);
        const isAnc = edge.target_port === 'anc' || edge.source_id === 'anc_input';
        let toPin: GraphEdge['toPin'] = 'pin-in';
        if (toNode === 'anc_filter') toPin = edge.target_port === 'anc' ? 'pin-in-anc' : 'pin-in-main';
        return { id: `hydrated_e_${idx + 1}`, fromNode: fromDomNodeId(edge.source_id), fromPin: 'pin-out', toNode, toPin, isAnc };
      });
    }

    const layoutSec = (settings.layout as Record<string, unknown>) || {};
    const positions = layoutSec.node_positions as Record<string, { x: number; y: number }> | undefined;
    if (positions && typeof positions === 'object') {
      for (const [domId, pos] of Object.entries(positions)) {
        if (!pos || typeof pos.x !== 'number' || typeof pos.y !== 'number') continue;
        const nid = fromDomNodeId(domId);
        if (ALL_CANVAS_NODES.includes(nid)) nodePositions[nid] = { x: pos.x, y: pos.y };
      }
    }

    const uiSec = (settings.ui as Record<string, unknown>) || {};
    if (typeof uiSec.window_width === 'number' && typeof uiSec.window_height === 'number') {
      setWindowSize(uiSec.window_width, uiSec.window_height, true);
    }

    const aud = graphSec.audition as Record<string, unknown> | undefined;
    if (aud && Array.isArray(aud.selected_node_ids)) syncAuditionStateFromServer(aud);

    if (status && typeof status.storage_location === 'string') ui.storagePath = status.storage_location;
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
    const inputs = (data.inputs as AudioDeviceItem[]) || [];
    bridge.inputDevices = inputs;
    if (inputs.length === 0) return false;
    const active = pickDefaultInputDevice(inputs);
    if (!active) return false;
    globalState.mic = active.name;
    nodeStates.input.dev = active.name;
    return true;
  } catch {
    return false;
  }
}

/** Keep the health report of the filters. */
export function applyDspHealth(health: unknown, errors: unknown): boolean {
  bridge.latestDspHealth = health && typeof health === 'object' ? (health as Record<string, unknown>) : null;
  bridge.latestDspErrors = errors && typeof errors === 'object' ? (errors as Record<string, unknown>) : null;
  return true;
}

/** Read everything the app holds now. */
export async function loadInitialState(): Promise<boolean> {
  try {
    const res = await apiCall('GET', '/api/state');
    const data = dataOf(res);
    if (!isSuccess(res) || !data) return false;
    if (typeof data.instance === 'number') serverInstance = data.instance;
    const cfg = (data.engine_config as Record<string, unknown>) || {};
    if (cfg.buffer_size) {
      globalState.buffer = String(cfg.buffer_size);
      player.setEngineBufferSize(Number(cfg.buffer_size));
    }
    bridge.monitorEnabled = Boolean(cfg.monitor_enabled);
    if (!bridge.monitorEnabled && player.isPlaying()) await player.stop();
    if (data.environment) applyEnvironmentState(data.environment as EnvironmentState);
    if (data.settings) {
      const engineInputIdx = typeof cfg.input_device_index === 'number' ? cfg.input_device_index : null;
      applyHydratedSettings(
        data.settings as Record<string, unknown>,
        (data.settings_status as Record<string, unknown>) || null,
        engineInputIdx,
      );
    }
    if (cfg.buffer_size) {
      globalState.buffer = String(cfg.buffer_size);
      player.setEngineBufferSize(Number(cfg.buffer_size));
    }
    const aud = data.audition as Record<string, unknown> | undefined;
    if (aud && Array.isArray(aud.selected_node_ids)) syncAuditionStateFromServer(aud);
    if (data.environment) applyEnvironmentState(data.environment as EnvironmentState);
    bridge.isRecording = Boolean(data.is_recording);
    bridge.voiceDelayText = voiceDelayText(data.voice_delay_ms);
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
  const status = (typeof raw === 'string' ? raw : '') as EngineStatus | '';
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
  const global = settings && typeof settings === 'object' ? (settings as Record<string, unknown>).global : null;
  const enabled = global && typeof global === 'object' ? (global as Record<string, unknown>).game_warning : null;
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
  bridge.voiceDelayText = voiceDelayText(data.voice_delay_ms);
  return noteServerInstance(data.instance) ? reloadAfterRestart() : false;
}

/** Without an answer the last delay is no longer known to be true; it is typed into OBS. */
function forgetVoiceDelay(): boolean {
  bridge.voiceDelayText = NO_VALUE;
  return false;
}

/** Read the state of the app again, as the regular poll. */
export async function refreshDspHealth(): Promise<boolean> {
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
  const peakDb = typeof packet.output_peak_dbfs === 'number' ? packet.output_peak_dbfs.toFixed(1) : '-120.0';
  const dspUs = typeof packet.total_dsp_us === 'number' ? packet.total_dsp_us : 0;
  const dspText = dspUs >= 1000 ? `${(dspUs / 1000).toFixed(2)} ms` : `${dspUs.toFixed(0)} µs`;
  bridge.isOffline = false;
  bridge.outputPeakText = withMinusSign(`${peakDb} dB`);
  bridge.dspTimeText = dspText;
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
    healthTimerId = window.setInterval(() => void refreshDspHealth(), DSP_HEALTH_POLL_MS);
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
