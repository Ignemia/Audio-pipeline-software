// Transport: live browser monitor, dual-track A/B recording, echo test sound.
import { computed } from 'vue';
import { AecEchoTestBurstPlayer } from '../audio/AecEchoBurstPlayer';
import { BrowserAudioMonitorPlayer } from '../audio/MonitorRingWorklet';
import { compareHash } from '../constants/appTabs';
import { TOAST_RECORDING_LINK_MS } from '../constants/toastConstants';
import { createSpeakerShare, type PausableMonitor } from './speakerShare';
import { refreshRecordingCount, showToast } from './wsBridge';
import { isServerMonitor, monitorTargetLabel } from './wsOutputRouting';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';
import { bridge, globalState, reviewHref } from './wsState';

export const player = new BrowserAudioMonitorPlayer();
let recTimerId: number | null = null;

function syncPlayerFlag(): void {
  bridge.playerPlaying = player.isPlaying();
}

/** Lets another sound of the app play alone: the echo test, or a take in Compare. */
const monitorHost: PausableMonitor = {
  isMonitorPlaying: () => bridge.monitorEnabled && player.isPlaying(),
  pauseMonitor: async () => {
    await player.stop();
    syncPlayerFlag();
  },
  resumeMonitorIfAllowed: async () => {
    if (bridge.monitorEnabled && !isServerMonitor() && !player.isPlaying()) {
      await player.start('/api/audio/monitor/stream', (reason) => handleMonitorStreamEnded(reason));
      syncPlayerFlag();
    }
  },
};

/** The live monitor waits while a take plays in Compare. */
export const shareSpeakers = createSpeakerShare(monitorHost);

export const burstPlayer = new AecEchoTestBurstPlayer({
  ...monitorHost,
  onBurstStateChange: (playing) => {
    bridge.burstPlaying = playing;
  },
});

export const monitorButton = computed(() => {
  // D6 (Task 21-002A): monitoring keeps playing during A/B recording.
  if (bridge.monitorEnabled && isServerMonitor()) return { cls: 'is-active', label: 'ON (SERVER)' };
  if (bridge.monitorEnabled && bridge.playerPlaying) return { cls: 'is-active', label: 'ON' };
  if (bridge.monitorEnabled && !bridge.playerPlaying) return { cls: 'is-muted-note', label: 'CLICK TO LISTEN' };
  return { cls: '', label: 'OFF' };
});

export const recordLabel = computed(() => (bridge.isRecording ? bridge.recLabel || 'Stop 0:00' : 'Rec A/B'));
export const popupRecordLabel = computed(() => (bridge.isRecording ? bridge.recLabel || 'Stop 0:00' : 'Rec Solo A/B'));

export function updateTransportAfterStateLoad(): boolean {
  syncPlayerFlag();
  return true;
}

export function handleMonitorStreamEnded(reason: string): boolean {
  if (!bridge.isRecording) {
    bridge.monitorEnabled = false;
    showToast(`Monitor stream ended: ${reason || 'disconnected'}`, 'error');
  }
  syncPlayerFlag();
  return true;
}

export async function toggleMonitor(): Promise<boolean> {
  if (!bridge.online) {
    showToast('Start the Python backend (python main.py -w 8765 -hl) for live browser monitoring.', 'error');
    return false;
  }
  const server = isServerMonitor();
  const nextEnabled = server ? !bridge.monitorEnabled : !(bridge.monitorEnabled && player.isPlaying());
  try {
    if (nextEnabled && !server) {
      player.setEngineBufferSize(parseInt(globalState.buffer, 10));
      await player.prepareAudioContext();
    }
    const res = await apiCall('POST', '/api/monitor', { enabled: nextEnabled });
    if (!res.ok || !isSuccess(res)) {
      if (nextEnabled) await player.stop();
      bridge.monitorEnabled = false;
      syncPlayerFlag();
      showToast(`Monitor error: ${messageOf(res, 'Unable to start audio device')}`, 'error');
      return false;
    }
    bridge.monitorEnabled = nextEnabled;
    if (server) {
      showToast(nextEnabled ? `🎧 Server monitoring active → ${monitorTargetLabel()}` : 'Monitoring paused', nextEnabled ? 'success' : '');
    } else if (nextEnabled) {
      const data = dataOf(res);
      const streamUrl = (data && typeof data.stream_url === 'string' && data.stream_url) || '/api/audio/monitor/stream';
      await player.start(streamUrl, (reason) => handleMonitorStreamEnded(reason));
      const target = player.getOutputDevice() ? globalState.phones : 'active browser output';
      showToast(`🎧 Live browser monitoring active (48 kHz mono → ${target})`, 'success');
    } else {
      await player.stop();
      showToast('Monitoring paused');
    }
    syncPlayerFlag();
    return true;
  } catch (err) {
    if (nextEnabled) await player.stop();
    syncPlayerFlag();
    showToast(`Monitor connection failed: ${err instanceof Error ? err.message : String(err)}`, 'error');
    return false;
  }
}

function startRecTimer(): void {
  stopRecTimer();
  const tick = (): void => {
    const sec = Math.floor((Date.now() - bridge.recStartEpochMs) / 1000);
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    bridge.recLabel = `Stop ${mins}:${rem < 10 ? '0' : ''}${rem}`;
  };
  recTimerId = window.setInterval(tick, 250);
}

function stopRecTimer(): void {
  if (recTimerId) window.clearInterval(recTimerId);
  recTimerId = null;
  bridge.recLabel = '';
}

export async function toggleRecord(): Promise<boolean> {
  if (!bridge.online) {
    showToast('Start the Python backend to capture synchronized Raw + Filter WAV takes.', 'error');
    return false;
  }
  if (!bridge.isRecording) {
    try {
      const res = await apiCall('POST', '/api/recordings/start', {});
      if (!res.ok || !isSuccess(res)) {
        showToast(`Recording error: ${messageOf(res, 'Unable to start recording')}`, 'error');
        return false;
      }
      bridge.isRecording = true;
      bridge.recStartEpochMs = Date.now();
      startRecTimer();
      const data = dataOf(res);
      const aud = data && (data.audition as Record<string, unknown> | undefined);
      const label = (aud && typeof aud.label === 'string' && aud.label) || 'Selected Monitor';
      showToast(`⏺ Recording Raw Mic + ${label} (monitor keeps playing)`, 'success');
      return true;
    } catch (err) {
      showToast(`Recording failed: ${err instanceof Error ? err.message : String(err)}`, 'error');
      return false;
    }
  }
  try {
    const res = await apiCall('POST', '/api/recordings/stop', {});
    bridge.isRecording = false;
    stopRecTimer();
    await refreshRecordingCount();
    syncPlayerFlag();
    const d = dataOf(res);
    if (res.ok && isSuccess(res) && d) {
      bridge.latestRecordingId = typeof d.recording_id === 'string' ? d.recording_id : null;
      const href = compareHash(String(d.recording_id));
      reviewHref.value = href;
      showToast(`✓ Saved ${String(d.audition_label)} (${Number(d.duration_sec).toFixed(1)}s)`, 'success', TOAST_RECORDING_LINK_MS, {
        href,
        text: 'Open in Compare ↗',
      });
      return true;
    }
    showToast(`Recording finalize warning: ${messageOf(res, 'Unknown error')}`, 'error');
    return false;
  } catch (err) {
    bridge.isRecording = false;
    stopRecTimer();
    syncPlayerFlag();
    showToast(`Stop recording failed: ${err instanceof Error ? err.message : String(err)}`, 'error');
    return false;
  }
}

export async function toggleAecEchoTestBurst(): Promise<boolean> {
  return burstPlayer.playBurst();
}
