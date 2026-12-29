// Microphone <option> labels shared by the Settings tab (#ra-cfg-mic) and the Mic Input popup.
import { LOW_QUALITY_MAX_HZ } from '../constants/micConstants';
import type { AudioDeviceItem } from '../types/pipeline';
import { unlistedReason, unreadText, withSavedDevice, type ReadOutcome } from './deviceOptions';
import { deviceText } from './deviceText';

/** One entry of the microphone list. */
export interface MicOption { value: string; label: string }

/** The microphone to start with; a real one before a virtual one. */
export function pickDefaultInputDevice(devices: AudioDeviceItem[]): AudioDeviceItem | undefined {
  if (devices.length === 0) return undefined;
  const physical = devices.filter((d) => !d.is_virtual);
  const candidates = physical.length > 0 ? physical : devices;
  return candidates.find((d) => d.is_default) ?? candidates[0];
}

/** How a microphone is named in the list. */
export function micDeviceLabel(dev: AudioDeviceItem): string {
  const rates = Array.isArray(dev.rates) ? dev.rates : [];
  return `[${dev.host_api}] ${deviceText(dev.name, rates[0], dev.is_default)}`;
}

/** The entries of the microphone list with the saved one; one that says why while there is none. */
export function micOptionsFor(devices: AudioDeviceItem[], saved: string, read: ReadOutcome): MicOption[] {
  const listed = devices.map((d) => ({ value: d.name, label: micDeviceLabel(d) }));
  const empty = [{ value: '', label: unreadText(read) || 'No microphone found' }];
  return withSavedDevice(listed.length > 0 ? listed : empty, saved, unlistedReason(read));
}

/** True when the microphone offers only telephone sample rates. */
export function isLowQualityMic(dev: AudioDeviceItem | undefined): boolean {
  const rates = dev?.rates ?? [];
  return rates.length > 0 && Math.max(...rates) <= LOW_QUALITY_MAX_HZ;
}
