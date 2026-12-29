// The live monitor and the echo test sound.
import { API_PATHS } from '../constants/apiPaths';
import { computed, reactive } from 'vue';
import { AecEchoTestBurstPlayer } from '../audio/AecEchoTestBurstPlayer';
import { BrowserAudioMonitorPlayer } from '../audio/BrowserAudioMonitorPlayer';
import { SYSTEM_SPEAKERS_TEXT, MONITOR_BUTTON_LOOKS, type MonitorButtonState } from '../constants/monitorOutput';
import { APP_NOT_RUNNING_TOAST } from '../constants/toastConstants';
import { ENGINE_INPUT_LOST } from '../types/engineStatus';
import type { PausableMonitor } from '../types/pausableMonitor';
import { text } from './apiValues';
import { connection } from './connection';
import { createSpeakerShare } from './speakerShare';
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

/** Play nothing in this page and free the sound device. */
export async function stopPlayingInPage(): Promise<void> {
  if (player.isPlaying()) await player.stop();
  syncPlayerFlag();
}

/** Take over whether the app says that the live monitor is on; when it is off, this page plays nothing either. */
export async function adoptMonitorState(isOn: boolean): Promise<void> {
  liveMonitor.monitorEnabled = isOn;
  if (isOn) syncPlayerFlag();
  else await stopPlayingInPage();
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

/** The stream ended on its own: say why, and free the sound device. */
function handleMonitorStreamEnded(reason: string): void {
  liveMonitor.monitorEnabled = false;
  syncPlayerFlag();
  showToast(`You no longer hear yourself. ${reason || 'The connection ended.'}`, 'error');
  void player.stop();
}

/** Say where the monitor is heard; without a microphone, that it is heard once that is back. */
function tellMonitorOn(isServer: boolean, isWaiting: boolean): void {
  if (isWaiting) showToast('🎧 You will hear yourself once the microphone is back.', 'success');
  else if (isServer) showToast(`🎧 You now hear yourself through ${monitorTargetLabel()}`, 'success');
  else {
    const target = player.getOutputDevice() ? globalState.phones : SYSTEM_SPEAKERS_TEXT;
    showToast(`🎧 You now hear yourself through ${target}`, 'success');
  }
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
    if (!isServer) {
      const streamUrl = text(dataOf(res)?.stream_url) || API_PATHS.monitorStream;
      await player.start(streamUrl, (reason) => handleMonitorStreamEnded(reason));
    }
    tellMonitorOn(isServer, dataOf(res)?.engine_status === ENGINE_INPUT_LOST);
    syncPlayerFlag();
    return true;
  } catch (err) {
    await player.stop();
    syncPlayerFlag();
    showToast(`Live monitoring could not be started. ${failureText(err)}`, 'error');
    return false;
  }
}

/** The app did not switch the monitor off: this page is silent all the same, a monitor of the app still plays. */
async function tellNotStopped(reason: string): Promise<false> {
  if (isServerMonitor()) {
    showToast(`Live monitoring could not be stopped. ${reason}`, 'error');
    return false;
  }
  await adoptMonitorState(false);
  showToast(`You no longer hear yourself, but the app did not confirm it. ${reason}`, 'error');
  return false;
}

/** Switch live monitoring off. */
async function stopMonitor(): Promise<boolean> {
  try {
    const res = await apiCall('POST', API_PATHS.monitor, { enabled: false });
    if (!isSuccess(res)) return await tellNotStopped(messageOf(res, REFUSED_TEXT));
    await adoptMonitorState(false);
    showToast('You no longer hear yourself');
    return true;
  } catch (err) {
    return tellNotStopped(failureText(err));
  }
}

let isRequestOpen = false;

/** Switch live monitoring on or off; a click while the app still owes an answer does nothing. */
export async function toggleMonitor(): Promise<boolean> {
  if (!connection.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'listen live'), 'error');
    return false;
  }
  if (isRequestOpen) return false;
  isRequestOpen = true;
  try {
    const isHeard = liveMonitor.monitorEnabled && (isServerMonitor() || player.isPlaying());
    return await (isHeard ? stopMonitor() : startMonitor());
  } finally {
    isRequestOpen = false;
  }
}
