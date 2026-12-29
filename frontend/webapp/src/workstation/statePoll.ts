// GET /api/state: everything at the start, then regularly what changes by itself.
import { API_PATHS } from '../constants/apiPaths';
import { DspHealthUiConstants } from '../constants/dspHealthUiConstants.ts';
import { DSP_HEALTH_POLL_MS } from '../constants/pollingConstants';
import { TOAST_MIC_LOST_MS } from '../constants/toastConstants';
import type { EngineStatus } from '../types/engineStatus';
import type { EnvironmentState } from '../types/pipeline';
import { num, numOrNull, record, recordOrNull, text } from './apiValues';
import { refreshDenoiseStatus } from './denoiseStore';
import { createPoller } from './polling';
import { applyEnvironmentState, applyHydratedSettings } from './settingsHydration';
import { refillSettings } from './settingsSession';
import { showToast } from './toast';
import { syncAuditionStateFromServer } from './wsAudition';
import { fetchData } from './wsHttp';
import { applyMonitorOutput } from './wsMonitorOutput';
import { loadOutputRouting, loadServerDevices } from './wsOutputRouting';
import { refillNodePopup } from './wsPopup';
import { bridge, globalState } from './wsState';
import { adoptBufferSize, player, syncPlayerFlag } from './wsTransport';

const ENGINE_INPUT_LOST: EngineStatus = 'INPUT_LOST';
const ENGINE_RUNNING: EngineStatus = 'RUNNING';
let lastEngineStatus: EngineStatus | '' = ''; // KD-017: toast when the mic is lost and when it comes back
let serverInstance: number | null = null;

/** Keep the health report of the filters. */
export function applyDspHealth(health: unknown, errors: unknown): boolean {
  bridge.latestDspHealth = recordOrNull(health);
  bridge.latestDspErrors = recordOrNull(errors);
  return true;
}

/** Read everything the app holds now. */
export async function loadInitialState(): Promise<boolean> {
  try {
    const data = await fetchData(API_PATHS.state);
    if (!data) return false;
    serverInstance = numOrNull(data.instance) ?? serverInstance;
    const cfg = record(data.engine_config);
    const heard = record(data.audition);
    const audition = Array.isArray(heard.selected_node_ids) ? heard : undefined;
    bridge.monitorEnabled = Boolean(cfg.monitor_enabled);
    if (!bridge.monitorEnabled && player.isPlaying()) await player.stop();
    const isFilled = applyHydratedSettings(recordOrNull(data.settings), {
      status: recordOrNull(data.settings_status), engineInputIndex: numOrNull(cfg.input_device_index), audition,
    });
    if (isFilled) void applyMonitorOutput(globalState.phones);
    else if (audition) syncAuditionStateFromServer(audition);
    if (cfg.buffer_size) adoptBufferSize(Number(cfg.buffer_size)); // the engine may run with another one than saved
    applyEnvironmentState(data.environment as EnvironmentState | undefined);
    bridge.isRecording = Boolean(data.is_recording);
    bridge.voiceDelayMs = num(data.voice_delay_ms);
    applyDspHealth(data[DspHealthUiConstants.HEALTH_KEY], data[DspHealthUiConstants.ERRORS_KEY]);
    syncPlayerFlag();
    return true;
  } catch {
    return false;
  }
}

/** Say when the microphone stream stops and when it is back. */
function noteEngineStatus(raw: unknown): boolean {
  const status = text(raw) as EngineStatus | '';
  if (status === ENGINE_INPUT_LOST && lastEngineStatus !== ENGINE_INPUT_LOST) {
    showToast('🎙️ Microphone stream stopped. Reconnecting…', 'error', TOAST_MIC_LOST_MS);
  } else if (status === ENGINE_RUNNING && lastEngineStatus === ENGINE_INPUT_LOST) {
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
    await loadServerDevices();
    await loadOutputRouting();
    if (await loadInitialState()) refillNodePopup();
    refillSettings(true); // after a restart the user's unsaved changes still wait
    void refreshDenoiseStatus();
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

/**
 * The app does not answer: the status bar says so, and nothing it reported last stays as if it were
 * true now. Changes are still sent, so that each one says itself when it is lost.
 */
export function noteServerGone(): boolean {
  bridge.isOffline = true;
  bridge.voiceDelayMs = 0; // it is typed into OBS
  applyDspHealth(null, null);
  return false;
}

/** The denoise and output cards tell what runs now, also while their dialogs are closed. */
function refreshRunningNodes(): void {
  void refreshDenoiseStatus();
  void loadOutputRouting();
}

/** The regular poll of the app's state: health, microphone, delay, game warning, running nodes and restarts. */
export async function pollServerState(): Promise<boolean> {
  if (!bridge.online) return false;
  try {
    const data = await fetchData(API_PATHS.state);
    if (!data) return noteServerGone();
    bridge.isOffline = false;
    refreshRunningNodes();
    await applyHealthPoll(data);
    return applyDspHealth(data[DspHealthUiConstants.HEALTH_KEY], data[DspHealthUiConstants.ERRORS_KEY]);
  } catch {
    return noteServerGone();
  }
}

/** Asks for the state again every few seconds. */
export const statePoller = createPoller(pollServerState, DSP_HEALTH_POLL_MS);
