// Transport: live browser monitor, dual-track A/B recording, echo test sound.
import { API_PATHS } from '../constants/apiPaths';
import { computed } from 'vue';
import { AecEchoTestBurstPlayer } from '../audio/AecEchoTestBurstPlayer';
import { BrowserAudioMonitorPlayer } from '../audio/BrowserAudioMonitorPlayer';
import { APP_SAMPLE_RATE_LABEL } from '../constants/audioConstants';
import { MONITOR_BUTTON_LOOKS, type MonitorButtonState } from '../constants/monitorOutput';
import { compareHash } from '../constants/appTabs';
import { APP_NOT_RUNNING_TOAST, TOAST_RECORDING_LINK_MS } from '../constants/toastConstants';
import { record, text } from './apiValues';
import { heardNameOf } from './auditionLabel';
import { createSpeakerShare, type PausableMonitor } from './speakerShare';
import { refreshRecordingCount } from './recordingCount';
import { showToast } from './toast';
import { isServerMonitor, monitorTargetLabel } from './wsOutputRouting';
import { acceptedData, apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { bridge, globalState, reviewHref } from './wsState';

export const player = new BrowserAudioMonitorPlayer();
let recTimerId: number | null = null;

/** Take over whether the monitor player plays. */
export function syncPlayerFlag(): void {
  bridge.playerPlaying = player.isPlaying();
}

/** Take a buffer size over, for the settings and for the monitor player. */
export function adoptBufferSize(samples: number): void {
  globalState.buffer = String(samples);
  player.setEngineBufferSize(samples);
}

/** Lets another sound of the app play alone: the echo test, or a take in Compare. */
const monitorHost: PausableMonitor = {
  /** True while the monitor plays in this page. */
  isMonitorPlaying: () => bridge.monitorEnabled && player.isPlaying(),
  /** Let the monitor wait. */
  pauseMonitor: async () => {
    await player.stop();
    syncPlayerFlag();
  },
  /** Let the monitor play again if it still should. */
  resumeMonitorIfAllowed: async () => {
    if (bridge.monitorEnabled && !isServerMonitor() && !player.isPlaying()) {
      await player.start(API_PATHS.monitorStream, (reason) => handleMonitorStreamEnded(reason));
      syncPlayerFlag();
    }
  },
};

/** The live monitor waits while a take plays in Compare. */
export const shareSpeakers = createSpeakerShare(monitorHost);

export const burstPlayer = new AecEchoTestBurstPlayer({
  ...monitorHost,
  /** Show whether the echo test plays. */
  onBurstStateChange: (playing) => {
    bridge.burstPlaying = playing;
  },
});

/** The state of the Monitor button. */
function monitorButtonState(): MonitorButtonState {
  // D6 (Task 21-002A): monitoring keeps playing during A/B recording.
  if (!bridge.monitorEnabled) return 'off';
  if (isServerMonitor()) return 'server';
  return bridge.playerPlaying ? 'on' : 'waiting';
}

export const monitorButton = computed(() => MONITOR_BUTTON_LOOKS[monitorButtonState()]);

export const recordLabel = computed(() => (bridge.isRecording ? bridge.recLabel || 'Stop 0:00' : 'Rec A/B'));
export const popupRecordLabel = computed(() => (bridge.isRecording ? bridge.recLabel || 'Stop 0:00' : 'Rec Solo A/B'));

/** The stream ended on its own: say why. */
export function handleMonitorStreamEnded(reason: string): boolean {
  if (!bridge.isRecording) {
    bridge.monitorEnabled = false;
    showToast(`Live monitoring stopped. ${reason || 'The connection ended.'}`, 'error');
  }
  syncPlayerFlag();
  return true;
}

/** Play the stream of the app in this page and say where it is heard. */
async function playInPage(streamUrl: string): Promise<void> {
  await player.start(streamUrl, (reason) => handleMonitorStreamEnded(reason));
  const target = player.getOutputDevice() ? globalState.phones : 'active browser output';
  showToast(`🎧 Live browser monitoring active (${APP_SAMPLE_RATE_LABEL} mono → ${target})`, 'success');
}

/** Switch live monitoring on; in this page unless the app plays it itself. */
async function startMonitor(): Promise<boolean> {
  const isServer = isServerMonitor();
  try {
    if (!isServer) {
      player.setEngineBufferSize(parseInt(globalState.buffer, 10));
      await player.prepareAudioContext(); // needs the click, so it comes before the request
    }
    const res = await apiCall('POST', API_PATHS.monitor, { enabled: true });
    if (!isSuccess(res)) {
      await player.stop();
      bridge.monitorEnabled = false;
      syncPlayerFlag();
      showToast(`Live monitoring could not be started. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    bridge.monitorEnabled = true;
    if (isServer) showToast(`🎧 Monitoring active → ${monitorTargetLabel()}`, 'success');
    else await playInPage(text(dataOf(res)?.stream_url) || API_PATHS.monitorStream);
    syncPlayerFlag();
    return true;
  } catch (err) {
    await player.stop();
    syncPlayerFlag();
    showToast(`Live monitoring could not be started. ${failureText(err)}`, 'error');
    return false;
  }
}

/** Switch live monitoring off. */
async function stopMonitor(): Promise<boolean> {
  try {
    const res = await apiCall('POST', API_PATHS.monitor, { enabled: false });
    bridge.monitorEnabled = false;
    if (isSuccess(res)) {
      if (!isServerMonitor()) await player.stop();
      showToast('Monitoring paused');
    } else {
      showToast(`Live monitoring could not be stopped. ${messageOf(res, REFUSED_TEXT)}`, 'error');
    }
    syncPlayerFlag();
    return isSuccess(res);
  } catch (err) {
    syncPlayerFlag();
    showToast(`Live monitoring could not be stopped. ${failureText(err)}`, 'error');
    return false;
  }
}

/** Switch live monitoring on or off. */
export async function toggleMonitor(): Promise<boolean> {
  if (!bridge.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'listen live'), 'error');
    return false;
  }
  const isHeard = bridge.monitorEnabled && (isServerMonitor() || player.isPlaying());
  return isHeard ? stopMonitor() : startMonitor();
}

/** Count the recording time on the button. */
function startRecTimer(): void {
  stopRecTimer();
  /** Write the time recorded so far. */
  const tick = (): void => {
    const sec = Math.floor((Date.now() - bridge.recStartEpochMs) / 1000);
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    bridge.recLabel = `Stop ${mins}:${rem < 10 ? '0' : ''}${rem}`;
  };
  recTimerId = window.setInterval(tick, 250);
}

/** Stop counting. */
function stopRecTimer(): void {
  if (recTimerId) window.clearInterval(recTimerId);
  recTimerId = null;
  bridge.recLabel = '';
}

/** Start an A/B recording. */
async function startRecording(): Promise<boolean> {
  try {
    const res = await apiCall('POST', `${API_PATHS.recordings}/start`, {});
    if (!isSuccess(res)) {
      showToast(`The recording did not start. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    bridge.isRecording = true;
    bridge.recStartEpochMs = Date.now();
    startRecTimer();
    const heard = record(dataOf(res)?.audition);
    const label = heardNameOf(heard.mode, heard.selected_node_ids, heard.label) || 'Selected Monitor';
    showToast(`⏺ Recording Raw Mic + ${label} (monitor keeps playing)`, 'success');
    return true;
  } catch (err) {
    showToast(`The recording did not start. ${failureText(err)}`, 'error');
    return false;
  }
}

/** Say what was saved, with a link to the take. */
function showSavedTake(take: Record<string, unknown>): void {
  const href = compareHash(String(take.recording_id));
  reviewHref.value = href;
  const saved = heardNameOf(take.audition_mode, take.selected_node_ids, take.audition_label);
  const notice = typeof take.notice === 'string' ? `. ${take.notice}` : '';
  showToast(`✓ Saved ${saved} (${Number(take.duration_sec).toFixed(1)}s)${notice}`, 'success', TOAST_RECORDING_LINK_MS, {
    href,
    text: 'Open in Compare ↗',
  });
}

/** Stop the recording and offer the take. */
async function stopRecording(): Promise<boolean> {
  try {
    const res = await apiCall('POST', `${API_PATHS.recordings}/stop`, {});
    bridge.isRecording = false;
    stopRecTimer();
    await refreshRecordingCount();
    syncPlayerFlag();
    const take = acceptedData(res);
    if (take) showSavedTake(take);
    else showToast(`The recording was not saved properly. ${messageOf(res, REFUSED_TEXT)}`, 'error');
    return take !== null;
  } catch (err) {
    bridge.isRecording = false;
    stopRecTimer();
    syncPlayerFlag();
    showToast(`The recording could not be stopped. ${failureText(err)}`, 'error');
    return false;
  }
}

/** Start or stop an A/B recording. */
export async function toggleRecord(): Promise<boolean> {
  if (!bridge.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'record'), 'error');
    return false;
  }
  return bridge.isRecording ? stopRecording() : startRecording();
}
