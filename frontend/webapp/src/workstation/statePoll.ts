// GET /api/state: everything at the start, then regularly what changes by itself.
import { reactive } from 'vue';
import { API_PATHS } from '../constants/apiPaths';
import { DSP_HEALTH_POLL_MS } from '../constants/pollingConstants';
import { TOAST_MIC_LOST_MS, TOAST_NOTICE_MS } from '../constants/toastConstants';
import type { DspHealthSummary } from './dspHealthSummary';
import { ENGINE_INPUT_LOST, type EngineStatus } from '../types/engineStatus';
import { adoptRecordingState, recordingMark } from './abRecording';
import { connection, setHydrating, setOffline } from './connection';
import { refreshDenoiseStatus } from './denoiseStore';
import { noteRevision, takeOverSettings } from './foreignChange';
import type { NodeDelay } from './nodeDelays';
import { createPoller } from './polling';
import { changeMark, isChangedSince } from './savedChange';
import { readServerState, type ServerState } from './serverState';
import { applyEnvironmentState, applyHydratedSettings } from './settingsHydration';
import { readSpeakerCapture } from './speakerCapture';
import { tellNewWarnings } from './settingsNotice';
import { refillSettings } from './settingsSession';
import { showToast } from './toast';
import { syncAuditionStateFromServer } from './wsAudition';
import { noteVirtualInput, takeVirtualInput } from './virtualInputWatch';
import { fetchData, writeMark } from './wsHttp';
import { applyMonitorOutput } from './wsMonitorOutput';
import { loadOutputRouting, loadServerDevices, outputRouting } from './wsOutputRouting';
import { refillNodePopup } from './wsPopup';
import { globalState } from './wsState';
import { adoptBufferSize, adoptMonitorState } from './wsTransport';

/** How the engine is doing. Only this module changes it. */
export const engineHealth = reactive({
  voiceDelayMs: 0, // total delay; 0 while it is not known
  nodeDelays: [] as NodeDelay[], // the share of each filter
  microphoneLosses: null as number | null,
  dspHealth: null as DspHealthSummary | null,
  hasFailed: false, // the sound could not start: no microphone, or it could not be opened
  speakerCapture: readSpeakerCapture(null), // how the app listens to the speakers
});

const ENGINE_FAILED: EngineStatus = 'ERROR';
const ENGINE_RUNNING: EngineStatus = 'RUNNING';
let lastEngineStatus: EngineStatus | '' = ''; // KD-017: toast when the mic is lost and when it comes back
let serverInstance: number | null = null;

/** Ask for the state of the app; null when it does not answer. */
async function requestServerState(): Promise<ServerState | null> {
  const data = await fetchData(API_PATHS.state);
  return data ? readServerState(data) : null;
}

/** Read everything the app holds now. */
export async function loadInitialState(): Promise<boolean> {
  try {
    const mark = recordingMark();
    const state = await requestServerState();
    if (!state) return false;
    serverInstance = state.instance ?? serverInstance;
    await adoptMonitorState(state.isMonitorOn);
    const isFilled = applyHydratedSettings(state.settings, {
      storagePath: state.storagePath, engineMicIndex: state.micIndex, audition: state.audition,
    });
    if (isFilled) {
      noteRevision(state.revision);
      void applyMonitorOutput(globalState.phones);
    } else if (state.audition) syncAuditionStateFromServer(state.audition);
    if (state.bufferSize !== null) adoptBufferSize(state.bufferSize); // the engine may run with another one than saved
    applyEnvironmentState(state.environment);
    adoptRecordingState(state, mark);
    engineHealth.voiceDelayMs = state.voiceDelayMs;
    engineHealth.nodeDelays = state.nodeDelays;
    engineHealth.microphoneLosses = state.microphoneLosses;
    engineHealth.dspHealth = state.health;
    engineHealth.hasFailed = state.engineStatus === ENGINE_FAILED;
    engineHealth.speakerCapture = state.speakerCapture;
    takeVirtualInput(outputRouting.masterDevice, outputRouting.master);
    return true;
  } catch {
    return false;
  }
}

/** Say when the microphone stream stops and when it is back. */
function noteEngineStatus(status: ServerState['engineStatus']): void {
  if (status === ENGINE_INPUT_LOST && lastEngineStatus !== ENGINE_INPUT_LOST) {
    showToast('🎙️ Microphone stream stopped. Reconnecting…', 'error', TOAST_MIC_LOST_MS);
  } else if (status === ENGINE_RUNNING && lastEngineStatus === ENGINE_INPUT_LOST) {
    showToast('🎙️ Microphone reconnected', 'success');
  }
  lastEngineStatus = status;
}

/**
 * Remembers the server's process id; true when it changed, which means the app restarted. A new one is
 * remembered once its settings are read, so that the next poll tries again when that fails.
 */
function noteServerInstance(instance: number | null): boolean {
  if (instance === null) return false;
  if (serverInstance !== null && serverInstance !== instance) return true;
  serverInstance = instance;
  return false;
}

/** After a restart (new denoise model): show the new process's settings, not our old ones. */
async function reloadAfterRestart(): Promise<boolean> {
  setHydrating(true);
  try {
    await loadServerDevices();
    await loadOutputRouting();
    const isRead = await loadInitialState();
    if (isRead) refillNodePopup();
    refillSettings(true); // after a restart the user's unsaved changes still wait
    void refreshDenoiseStatus();
    if (isRead) showToast('The app restarted', 'success');
    else showToast('The app restarted, but its settings could not be read. Reload this page before you change anything.', 'error', TOAST_NOTICE_MS);
    return isRead;
  } finally {
    setHydrating(false);
  }
}

/** The marks of the moment a poll asked: what changed here since is newer than its answer. */
interface PollMarks {
  recording: number;
  settings: number;
  writes: number;
}

/** Show what changes by itself, and settings that somebody else changed. */
async function applyPolledState(state: ServerState, marks: PollMarks, hasRestarted: boolean): Promise<boolean> {
  adoptRecordingState(state, marks.recording); // started or stopped in another tab, or an answer was lost
  noteEngineStatus(state.engineStatus);
  // "Don't warn me again" can be pressed in the game-start window; a stale page must not undo it.
  // The state may have been asked for before a change of the tick here.
  if (!isChangedSince('gameWarning', marks.settings)) {
    globalState.gameWarning = state.settings?.globals.gameWarning ?? globalState.gameWarning;
  }
  engineHealth.voiceDelayMs = state.voiceDelayMs;
  engineHealth.nodeDelays = state.nodeDelays;
  engineHealth.microphoneLosses = state.microphoneLosses;
  engineHealth.speakerCapture = state.speakerCapture;
  const isRead = !hasRestarted || (await reloadAfterRestart());
  if (!hasRestarted) await takeOverSettings(state, marks.writes);
  engineHealth.dspHealth = state.health;
  engineHealth.hasFailed = state.engineStatus === ENGINE_FAILED;
  if (isRead) tellNewWarnings(state.warnings); // else they wait: the page said that it could not read the settings
  return true;
}

/**
 * The app does not answer: the status bar says so, and nothing it reported last stays as if it were
 * true now. Changes are still sent, so that each one says itself when it is lost.
 */
export function noteServerGone(): boolean {
  setOffline(true);
  engineHealth.voiceDelayMs = 0; // it is typed into OBS
  engineHealth.nodeDelays = [];
  engineHealth.microphoneLosses = null;
  engineHealth.dspHealth = null;
  engineHealth.hasFailed = false;
  engineHealth.speakerCapture = readSpeakerCapture(null);
  return false;
}

/** The denoise and output cards tell what runs now, also while their dialogs are closed. */
function refreshRunningNodes(hasRestarted: boolean): void {
  void refreshDenoiseStatus();
  if (hasRestarted) return; // the reload reads the routing, and a restart is no loss of the virtual input
  void loadOutputRouting().then((isRead) => isRead && noteVirtualInput(outputRouting.masterDevice, outputRouting.master));
}

/** The regular poll of the app's state: health, microphone, recording, delay, game warning, running nodes and restarts. */
export async function pollServerState(): Promise<boolean> {
  if (!connection.online) return false;
  try {
    const marks = { recording: recordingMark(), settings: changeMark(), writes: writeMark() };
    const state = await requestServerState();
    if (!state) return noteServerGone();
    setOffline(false);
    const hasRestarted = noteServerInstance(state.instance);
    refreshRunningNodes(hasRestarted);
    return await applyPolledState(state, marks, hasRestarted);
  } catch {
    return noteServerGone();
  }
}

/** Asks for the state again every few seconds. */
export const statePoller = createPoller(pollServerState, DSP_HEALTH_POLL_MS);
