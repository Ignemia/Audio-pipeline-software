// Connects the page to the app and lets it go again.
import { API_PATHS } from '../constants/apiPaths';
import { refreshRecordingCount } from './abRecording';
import { setHydrating, setOnline } from './connection';
import { refreshDenoiseStatus } from './denoiseStore';
import { loadInitialState, noteServerGone, statePoller } from './statePoll';
import { startTelemetryTransport, stopTelemetryTransport } from './telemetryFeed';
import { apiCall, isSuccess } from './wsHttp';
import { initMonitorOutputWatcher } from './wsMonitorOutput';
import { loadOutputRouting, loadServerDevices } from './wsOutputRouting';

let stopDeviceWatch: (() => void) | null = null;

/** Connect to the app and load its state. */
export async function initBridge(): Promise<boolean> {
  setHydrating(true);
  try {
    const res = await apiCall('GET', API_PATHS.health);
    if (!isSuccess(res)) throw new Error('Backend unhealthy');
    setOnline(true);
    if (!stopDeviceWatch) stopDeviceWatch = initMonitorOutputWatcher();
    await loadServerDevices();
    await loadOutputRouting(); // before state: a server monitor skips browser sink routing
    await loadInitialState();
    void refreshDenoiseStatus(); // the node card shows what really runs
    await refreshRecordingCount();
    startTelemetryTransport();
    statePoller.start();
    return true;
  } catch {
    setOnline(false);
    return noteServerGone();
  } finally {
    setHydrating(false);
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
