// Monitor output device selection (KD-006): lists browser audiooutput devices and routes the live monitor.
import { TOAST_LONG_MS } from '../constants/toastConstants';
import { reactive } from 'vue';
import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import type { MonitorOutputDevice } from '../types/monitorOutput';
import { showToast } from './wsBridge';
import { isServerMonitor } from './wsOutputRouting';
import { globalState } from './wsState';
import { player } from './wsTransport';

const catalog = new MonitorOutputDeviceCatalog();
const MISSING_KEY = 'ra.monitorOutput.missingLabel'; // per-tab: a reload must not repeat the same missing-device toast

/** The missing monitor device already reported in this tab. */
function readReportedMissing(): string {
  try {
    return window.sessionStorage.getItem(MISSING_KEY) ?? '';
  } catch {
    return ''; // storage blocked: fall back to the in-memory flag
  }
}

/** Remember which missing device was reported. */
function writeReportedMissing(label: string): boolean {
  try {
    if (label) window.sessionStorage.setItem(MISSING_KEY, label);
    else window.sessionStorage.removeItem(MISSING_KEY);
    return true;
  } catch {
    return false;
  }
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

/** Play the monitor on the output with this name. */
export async function applyMonitorOutput(label: string): Promise<boolean> {
  if (!monitorOutput.routingSupported || isServerMonitor()) return false; // server monitor: no browser sink
  await refreshMonitorOutputs();
  const sinkId = catalog.resolveSinkId(label, monitorOutput.devices);
  const found = catalog.isDefaultLabel(label) || sinkId !== MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
  if (!found && monitorOutput.missingLabel !== label) {
    const msg = monitorOutput.labelsHidden
      ? `Monitor plays on the OS default. If "${label}" is connected, open Settings → Show device names to route to it.`
      : `Monitor device "${label}" not found; playing on the OS default.`;
    showToast(msg, 'error', TOAST_LONG_MS);
  }
  monitorOutput.missingLabel = found ? '' : label;
  writeReportedMissing(monitorOutput.missingLabel);
  return player.setOutputDevice(sinkId);
}

/** Follow outputs that come and go; returns the function that stops it. */
export function initMonitorOutputWatcher(): () => void {
  player.setSinkFallbackHandler(() => {
    showToast('Could not open the selected monitor device; playing on the OS default.', 'error', TOAST_LONG_MS);
  });
  return catalog.onDeviceChange(() => void applyMonitorOutput(globalState.phones));
}
