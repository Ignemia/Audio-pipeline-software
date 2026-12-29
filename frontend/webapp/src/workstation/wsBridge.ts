// Connects the page to the app and lets it go again.
import { API_PATHS } from '../constants/apiPaths';
import { START_RETRY_MS } from '../constants/pollingConstants';
import { refreshRecordingCount } from './abRecording';
import { setHydrating, setOnline } from './connection';
import { refreshDenoiseStatus } from './denoiseStore';
import { createPoller } from './polling';
import { refillSettings } from './settingsSession';
import { loadInitialState, noteServerGone, statePoller } from './statePoll';
import { startTelemetryTransport, stopTelemetryTransport } from './telemetryFeed';
import { apiCall, isSuccess } from './wsHttp';
import { initMonitorOutputWatcher } from './wsMonitorOutput';
import { loadOutputRouting, loadServerDevices } from './wsOutputRouting';
import { refillNodePopup } from './wsPopup';

let stopDeviceWatch: (() => void) | null = null;
let isWanted = false; // false once the page is closed: an answer that comes later starts nothing
let tellConnected: () => void = () => {};

/**
 * One try to connect and to take over what the app holds. Only a page that has read the settings is
 * online: before that it shows its built-in defaults, and saving them would replace the user's.
 */
async function connect(): Promise<boolean> {
  setHydrating(true);
  try {
    const res = await apiCall('GET', API_PATHS.health);
    if (!isSuccess(res)) throw new Error('Backend unhealthy');
    if (!stopDeviceWatch) stopDeviceWatch = initMonitorOutputWatcher();
    await loadServerDevices();
    await loadOutputRouting(); // before state: a server monitor skips browser sink routing
    if (!(await loadInitialState())) throw new Error('The settings could not be read');
    await refreshRecordingCount();
    if (!isWanted) return false;
    setOnline(true);
    void refreshDenoiseStatus(); // the node card shows what really runs
    startTelemetryTransport();
    statePoller.start();
    tellConnected();
    return true;
  } catch {
    setOnline(false);
    return noteServerGone();
  } finally {
    setHydrating(false);
  }
}

/** Try again; what was opened meanwhile takes the app's values, only the user's own changes stay. */
async function connectLate(): Promise<void> {
  if (!(await connect())) return;
  retryPoller.stop();
  refillNodePopup();
  refillSettings(true);
}

const retryPoller = createPoller(connectLate, START_RETRY_MS);

/**
 * Connect to the app and load its state; false when the first try failed. Then it is tried again until
 * it works. onConnected is called once, when the settings are there.
 */
export async function initBridge(onConnected: () => void = () => {}): Promise<boolean> {
  isWanted = true;
  tellConnected = onConnected;
  retryPoller.stop();
  const isConnected = await connect();
  if (!isConnected && isWanted) retryPoller.start();
  return isConnected;
}

/** Stop all polls, streams and watchers. */
export function disposeBridge(): boolean {
  isWanted = false;
  retryPoller.stop();
  stopTelemetryTransport();
  statePoller.stop();
  if (stopDeviceWatch) stopDeviceWatch();
  stopDeviceWatch = null;
  return true;
}
