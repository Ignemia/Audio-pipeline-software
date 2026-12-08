// Monitor output device selection (KD-006): lists browser audiooutput devices and routes the live monitor.
import { reactive } from 'vue';
import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import type { MonitorOutputDevice } from '../types/monitorOutput';
import { showToast } from './wsBridge';
import { isServerMonitor } from './wsOutputRouting';
import { globalState } from './wsState';
import { player } from './wsTransport';

const catalog = new MonitorOutputDeviceCatalog();
const TOAST_MS = 5200;

export const monitorOutput = reactive({
  devices: [] as MonitorOutputDevice[],
  labelsHidden: false,
  routingSupported: catalog.isRoutingSupported(),
  missingLabel: '', // label already reported as missing; suppresses repeat toasts
});

export async function refreshMonitorOutputs(): Promise<boolean> {
  const listing = await catalog.listOutputs();
  monitorOutput.devices = listing.devices;
  monitorOutput.labelsHidden = listing.labelsHidden;
  return true;
}

export async function grantMonitorOutputLabels(): Promise<boolean> {
  await catalog.requestLabels();
  await refreshMonitorOutputs();
  if (monitorOutput.labelsHidden) {
    showToast('Device names are still hidden. Allow microphone access for this page in the browser (site settings).', 'error', TOAST_MS);
    return false;
  }
  await applyMonitorOutput(globalState.phones); // a saved device may resolve now
  return true;
}

export async function applyMonitorOutput(label: string): Promise<boolean> {
  if (!monitorOutput.routingSupported || isServerMonitor()) return false; // server monitor: no browser sink
  await refreshMonitorOutputs();
  const sinkId = catalog.resolveSinkId(label, monitorOutput.devices);
  const found = catalog.isDefaultLabel(label) || sinkId !== MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
  if (!found && monitorOutput.missingLabel !== label) {
    const msg = monitorOutput.labelsHidden
      ? `Monitor plays on the OS default. Open Settings → Show device names to route it to "${label}".`
      : `Monitor device "${label}" not found; playing on the OS default.`;
    showToast(msg, 'error', TOAST_MS);
  }
  monitorOutput.missingLabel = found ? '' : label;
  return player.setOutputDevice(sinkId);
}

export function initMonitorOutputWatcher(): () => void {
  player.setSinkFallbackHandler(() => {
    showToast('Could not open the selected monitor device; playing on the OS default.', 'error', TOAST_MS);
  });
  return catalog.onDeviceChange(() => void applyMonitorOutput(globalState.phones));
}
