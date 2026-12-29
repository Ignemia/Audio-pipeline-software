// Transport: live browser monitor, dual-track A/B recording, echo test sound.
import { API_PATHS } from '../constants/apiPaths';
import { computed } from 'vue';
import { AecEchoTestBurstPlayer } from '../audio/AecEchoTestBurstPlayer';
import { BrowserAudioMonitorPlayer } from '../audio/BrowserAudioMonitorPlayer';
import { APP_SAMPLE_RATE_LABEL } from '../constants/audioConstants';
import { MONITOR_BUTTON_LOOKS, type MonitorButtonState } from '../constants/monitorOutput';
import { compareHash } from '../constants/appTabs';
import { APP_NOT_RUNNING_TOAST, TOAST_RECORDING_LINK_MS } from '../constants/toastConstants';
import { heardNameOf } from './auditionLabel';
import { createSpeakerShare, type PausableMonitor } from './speakerShare';
import { refreshRecordingCount } from './recordingCount';
import { showToast } from './toast';
import { isServerMonitor, monitorTargetLabel } from './wsOutputRouting';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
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

/** Switch live monitoring on or off. */
export async function toggleMonitor(): Promise<boolean> {
  if (!bridge.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'listen live'), 'error');
    return false;
  }
  const server = isServerMonitor();
  const nextEnabled = server ? !bridge.monitorEnabled : !(bridge.monitorEnabled && player.isPlaying());
  const unswitched = `Live monitoring could not be ${nextEnabled ? 'started' : 'stopped'}.`;
  try {
    if (nextEnabled && !server) {
      player.setEngineBufferSize(parseInt(globalState.buffer, 10));
      await player.prepareAudioContext();
    }
    const res = await apiCall('POST', API_PATHS.monitor, { enabled: nextEnabled });
    if (!res.ok || !isSuccess(res)) {
      if (nextEnabled) await player.stop();
      bridge.monitorEnabled = false;
      syncPlayerFlag();
      showToast(`${unswitched} ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    bridge.monitorEnabled = nextEnabled;
    if (server) {
      showToast(nextEnabled ? `🎧 Monitoring active → ${monitorTargetLabel()}` : 'Monitoring paused', nextEnabled ? 'success' : 'plain');
    } else if (nextEnabled) {
      const data = dataOf(res);
      const streamUrl = (data && typeof data.stream_url === 'string' && data.stream_url) || API_PATHS.monitorStream;
      await player.start(streamUrl, (reason) => handleMonitorStreamEnded(reason));
      const target = player.getOutputDevice() ? globalState.phones : 'active browser output';
      showToast(`🎧 Live browser monitoring active (${APP_SAMPLE_RATE_LABEL} mono → ${target})`, 'success');
    } else {
      await player.stop();
      showToast('Monitoring paused');
    }
    syncPlayerFlag();
    return true;
  } catch (err) {
    if (nextEnabled) await player.stop();
    syncPlayerFlag();
    showToast(`${unswitched} ${failureText(err)}`, 'error');
    return false;
  }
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

/** Start or stop an A/B recording. */
export async function toggleRecord(): Promise<boolean> {
  if (!bridge.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'record'), 'error');
    return false;
  }
  if (!bridge.isRecording) {
    try {
      const res = await apiCall('POST', `${API_PATHS.recordings}/start`, {});
      if (!res.ok || !isSuccess(res)) {
        showToast(`The recording did not start. ${messageOf(res, REFUSED_TEXT)}`, 'error');
        return false;
      }
      bridge.isRecording = true;
      bridge.recStartEpochMs = Date.now();
      startRecTimer();
      const data = dataOf(res);
      const aud = data && (data.audition as Record<string, unknown> | undefined);
      const label = heardNameOf(aud?.mode, aud?.selected_node_ids, aud?.label) || 'Selected Monitor';
      showToast(`⏺ Recording Raw Mic + ${label} (monitor keeps playing)`, 'success');
      return true;
    } catch (err) {
      showToast(`The recording did not start. ${failureText(err)}`, 'error');
      return false;
    }
  }
  try {
    const res = await apiCall('POST', `${API_PATHS.recordings}/stop`, {});
    bridge.isRecording = false;
    stopRecTimer();
    await refreshRecordingCount();
    syncPlayerFlag();
    const d = dataOf(res);
    if (res.ok && isSuccess(res) && d) {
      const href = compareHash(String(d.recording_id));
      reviewHref.value = href;
      const saved = heardNameOf(d.audition_mode, d.selected_node_ids, d.audition_label);
      const notice = typeof d.notice === 'string' ? `. ${d.notice}` : '';
      showToast(`✓ Saved ${saved} (${Number(d.duration_sec).toFixed(1)}s)${notice}`, 'success', TOAST_RECORDING_LINK_MS, {
        href,
        text: 'Open in Compare ↗',
      });
      return true;
    }
    showToast(`The recording was not saved properly. ${messageOf(res, REFUSED_TEXT)}`, 'error');
    return false;
  } catch (err) {
    bridge.isRecording = false;
    stopRecTimer();
    syncPlayerFlag();
    showToast(`The recording could not be stopped. ${failureText(err)}`, 'error');
    return false;
  }
}
