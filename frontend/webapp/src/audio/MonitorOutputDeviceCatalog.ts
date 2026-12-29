// Stateless wrapper over navigator.mediaDevices for choosing the live monitor output (KD-006).
import type { MonitorOutputDevice, MonitorOutputListing } from '../types/monitorOutput';

/** The audio outputs of the browser that the live monitor can play on. */
export class MonitorOutputDeviceCatalog {
  static DEFAULT_SINK_ID = '';
  static PSEUDO_IDS: readonly string[] = ['default', 'communications'];

  /** True when this browser can send sound to a chosen output. */
  public isRoutingSupported(): boolean {
    return typeof AudioContext !== 'undefined' && 'setSinkId' in AudioContext.prototype && Boolean(navigator.mediaDevices);
  }

  /** The outputs under their names, and whether the browser still hides the names. */
  public async listOutputs(): Promise<MonitorOutputListing> {
    const empty: MonitorOutputListing = { devices: [], labelsHidden: false };
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.enumerateDevices !== 'function') return empty;
    try {
      const outputs = (await navigator.mediaDevices.enumerateDevices()).filter((device) => device.kind === 'audiooutput');
      const devices = outputs
        .filter((device) => device.deviceId !== '' && device.label !== '' && !MonitorOutputDeviceCatalog.PSEUDO_IDS.includes(device.deviceId))
        .map((device) => ({ deviceId: device.deviceId, label: device.label }));
      this.disambiguateLabels(devices);
      return { devices, labelsHidden: outputs.length > 0 && outputs.every((device) => device.label === '') };
    } catch {
      return empty;
    }
  }

  /** Ask for microphone access, which lets the browser show the device names. */
  public async requestLabels(): Promise<boolean> {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') return false;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      for (const track of stream.getTracks()) track.stop();
      return true;
    } catch {
      // NotReadableError (mic held exclusively by the server) still leaves the permission granted;
      // the caller re-lists and checks labelsHidden rather than trusting this result.
      return false;
    }
  }

  /**
   * Identical devices share a label; later ones get the first free " (2)", " (3)" suffix in
   * enumeration order. Real labels are reserved first so a suffix never collides with one.
   */
  private disambiguateLabels(devices: MonitorOutputDevice[]): boolean {
    const taken = new Set<string>();
    const duplicates: MonitorOutputDevice[] = [];
    for (const device of devices) {
      if (taken.has(device.label)) duplicates.push(device);
      else taken.add(device.label);
    }
    for (const device of duplicates) {
      let suffix = 2;
      while (taken.has(`${device.label} (${suffix})`)) suffix += 1;
      device.label = `${device.label} (${suffix})`;
      taken.add(device.label);
    }
    return true;
  }

  /** The browser's id of the output with this name; the default for an empty name or when it is not there. */
  public resolveSinkId(label: string, devices: MonitorOutputDevice[]): string {
    if (!label) return MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
    const hit = devices.find((device) => device.label === label);
    return hit ? hit.deviceId : MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
  }

  /** Call the handler when outputs come or go; returns the function that stops it. */
  public onDeviceChange(handler: () => void): () => void {
    const mediaDevices = navigator.mediaDevices;
    if (!mediaDevices) return () => undefined;
    mediaDevices.addEventListener('devicechange', handler);
    return () => mediaDevices.removeEventListener('devicechange', handler);
  }
}
