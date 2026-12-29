// Connects the page to the app and lets it go again.
import { API_PATHS } from '../constants/apiPaths';
import { refreshDenoiseStatus } from './denoiseStore';
import { refreshRecordingCount } from './recordingCount';
import { loadDevices } from './settingsHydration';
import { applyDspHealth, loadInitialState, statePoller } from './statePoll';
import { startTelemetryTransport, stopTelemetryTransport } from './telemetryFeed';
import { apiCall, isSuccess } from './wsHttp';
import { initMonitorOutputWatcher } from './wsMonitorOutput';
import { loadOutputRouting } from './wsOutputRouting';
import { bridge } from './wsState';

let stopDeviceWatch: (() => void) | null = null;

/** Say in the status bar that there is no app. */
function setOfflineBadge(label: string): boolean {
  bridge.isOffline = true;
  bridge.offlineText = label;
  return true;
}

/** Connect to the app and load its state. */
export async function initBridge(): Promise<boolean> {
  bridge.isHydrating = true;
  try {
    const res = await apiCall('GET', API_PATHS.health);
    if (!res.ok || !isSuccess(res)) throw new Error('Backend unhealthy');
    bridge.online = true;
    if (!stopDeviceWatch) stopDeviceWatch = initMonitorOutputWatcher();
    await loadDevices();
    await loadOutputRouting(); // before state: a server monitor skips browser sink routing
    await loadInitialState();
    void refreshDenoiseStatus(); // the node card shows what really runs
    await refreshRecordingCount();
    startTelemetryTransport();
    statePoller.start();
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
  stopTelemetryTransport();
  statePoller.stop();
  if (stopDeviceWatch) stopDeviceWatch();
  stopDeviceWatch = null;
  return true;
}
