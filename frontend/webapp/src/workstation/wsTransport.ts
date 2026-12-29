// The live monitor and the echo test sound.
import { API_PATHS } from '../constants/apiPaths';
import { computed, reactive } from 'vue';
import { AecEchoTestBurstPlayer } from '../audio/AecEchoTestBurstPlayer';
import { BrowserAudioMonitorPlayer } from '../audio/BrowserAudioMonitorPlayer';
import { APP_SAMPLE_RATE_LABEL } from '../constants/audioConstants';
import { MONITOR_BUTTON_LOOKS, type MonitorButtonState } from '../constants/monitorOutput';
import { APP_NOT_RUNNING_TOAST } from '../constants/toastConstants';
import { recording } from './abRecording';
import { text } from './apiValues';
import { connection } from './connection';
import { createSpeakerShare, type PausableMonitor } from './speakerShare';
import { showToast } from './toast';
import { isServerMonitor, monitorTargetLabel } from './wsOutputRouting';
import { apiCall, dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { globalState } from './wsState';

export const player = new BrowserAudioMonitorPlayer();

/** The live monitor and the echo test, as they run now. Only this module changes it. */
export const liveMonitor = reactive({
  monitorEnabled: false,
  playerPlaying: false,
  burstPlaying: false,
});

/** Take over whether the monitor player plays. */
function syncPlayerFlag(): void {
  liveMonitor.playerPlaying = player.isPlaying();
}

/** Take over whether the app says that the live monitor is on; when it is off, this page plays nothing either. */
export async function adoptMonitorState(isOn: boolean): Promise<void> {
  liveMonitor.monitorEnabled = isOn;
  if (!isOn && player.isPlaying()) await player.stop();
  syncPlayerFlag();
}

/** Take a buffer size over, for the settings and for the monitor player. */
export function adoptBufferSize(samples: number): void {
  globalState.buffer = String(samples);
  player.setEngineBufferSize(samples);
}

/** Lets another sound of the app play alone: the echo test, or a take in Compare. */
const monitorHost: PausableMonitor = {
  /** True while the monitor plays in this page. */
  isMonitorPlaying: () => liveMonitor.monitorEnabled && player.isPlaying(),
  /** Let the monitor wait. */
  pauseMonitor: async () => {
    await player.stop();
    syncPlayerFlag();
  },
  /** Let the monitor play again if it still should. */
  resumeMonitorIfAllowed: async () => {
    if (liveMonitor.monitorEnabled && !isServerMonitor() && !player.isPlaying()) {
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
    liveMonitor.burstPlaying = playing;
  },
});

/** The state of the Monitor button. */
function monitorButtonState(): MonitorButtonState {
  // D6 (Task 21-002A): monitoring keeps playing during A/B recording.
  if (!liveMonitor.monitorEnabled) return 'off';
  if (isServerMonitor()) return 'server';
  return liveMonitor.playerPlaying ? 'on' : 'waiting';
}

export const monitorButton = computed(() => MONITOR_BUTTON_LOOKS[monitorButtonState()]);

/** The stream ended on its own: say why. */
export function handleMonitorStreamEnded(reason: string): boolean {
  if (!recording.isRecording) {
    liveMonitor.monitorEnabled = false;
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
      liveMonitor.monitorEnabled = false;
      syncPlayerFlag();
      showToast(`Live monitoring could not be started. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      return false;
    }
    liveMonitor.monitorEnabled = true;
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
    liveMonitor.monitorEnabled = false;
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
  if (!connection.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'listen live'), 'error');
    return false;
  }
  const isHeard = liveMonitor.monitorEnabled && (isServerMonitor() || player.isPlaying());
  return isHeard ? stopMonitor() : startMonitor();
}
