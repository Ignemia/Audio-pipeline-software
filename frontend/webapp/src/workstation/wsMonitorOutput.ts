// Monitor output device selection (KD-006): lists browser audiooutput devices and routes the live monitor.
import { SYSTEM_SPEAKERS_TEXT } from '../constants/monitorOutput';
import { TOAST_LONG_MS } from '../constants/toastConstants';
import { reactive } from 'vue';
import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import type { MonitorOutputDevice } from '../types/monitorOutput';
import { readStored, removeStored, sessionStore, writeStored } from './safeStorage';
import { showToast } from './toast';
import { isServerMonitor } from './wsOutputRouting';
import { globalState } from './wsState';
import { player, stopPlayingInPage } from './wsTransport';

const catalog = new MonitorOutputDeviceCatalog();
const MISSING_KEY = 'ra.monitorOutput.missingLabel'; // per-tab: a reload must not repeat the same missing-device toast

/** The missing monitor device already reported in this tab; with storage blocked the in-memory flag counts. */
function readReportedMissing(): string {
  return readStored(MISSING_KEY, sessionStore) ?? '';
}

/** Remember which missing device was reported. */
function writeReportedMissing(label: string): boolean {
  return label ? writeStored(MISSING_KEY, label, sessionStore) : removeStored(MISSING_KEY, sessionStore);
}

export const monitorOutput = reactive({
  devices: [] as MonitorOutputDevice[],
  labelsHidden: false,
  routingSupported: catalog.isRoutingSupported(),
  missingLabel: readReportedMissing(), // label already reported as missing; suppresses repeat toasts across reloads
});

/** Read the outputs of the browser. */
export async function refreshMonitorOutputs(): Promise<boolean> {
  const listing = await catalog.listOutputs();
  monitorOutput.devices = listing.devices;
  monitorOutput.labelsHidden = listing.labelsHidden;
  return true;
}

/** Ask for access so that the device names show. */
export async function grantMonitorOutputLabels(): Promise<boolean> {
  await catalog.requestLabels();
  await refreshMonitorOutputs();
  if (monitorOutput.labelsHidden) {
    showToast('Device names are still hidden. Allow microphone access for this page in the browser (site settings).', 'error', TOAST_LONG_MS);
    return false;
  }
  await applyMonitorOutput(globalState.phones); // a saved device may resolve now
  return true;
}

/** Play the monitor on the output with this name; when the app plays it itself, this page plays nothing. */
export async function applyMonitorOutput(label: string): Promise<boolean> {
  if (isServerMonitor()) {
    await stopPlayingInPage();
    return false;
  }
  if (!monitorOutput.routingSupported) return false;
  await refreshMonitorOutputs();
  const sinkId = catalog.resolveSinkId(label, monitorOutput.devices);
  const found = !label || sinkId !== MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
  if (!found && monitorOutput.missingLabel !== label) {
    const msg = monitorOutput.labelsHidden
      ? `You hear yourself through ${SYSTEM_SPEAKERS_TEXT}. If "${label}" is connected, open Settings → Show device names to choose it.`
      : `"${label}" not found. You hear yourself through ${SYSTEM_SPEAKERS_TEXT}.`;
    showToast(msg, 'error', TOAST_LONG_MS);
  }
  monitorOutput.missingLabel = found ? '' : label;
  writeReportedMissing(monitorOutput.missingLabel);
  return player.setOutputDevice(sinkId);
}

/** Follow outputs that come and go; returns the function that stops it. */
export function initMonitorOutputWatcher(): () => void {
  player.setSinkFallbackHandler(() => {
    showToast(`Could not open the chosen device. You hear yourself through ${SYSTEM_SPEAKERS_TEXT}.`, 'error', TOAST_LONG_MS);
  });
  return catalog.onDeviceChange(() => void applyMonitorOutput(globalState.phones));
}
