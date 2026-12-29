// Microphone <option> labels shared by the Settings tab (#ra-cfg-mic) and the Mic Input popup.
import { LOW_QUALITY_MAX_HZ, MIC_SYSTEM_SEPARATOR, UNKNOWN_MIC_SYSTEM } from '../constants/micConstants';
import type { AudioDeviceItem } from '../types/pipeline';
import { unlistedReason, unreadText, withSavedDevice, type ReadOutcome } from './deviceOptions';
import { deviceText } from './deviceText';

/** One entry of the microphone list. */
export interface MicOption { value: string; label: string }

/** The microphone to start with; a real one before a virtual one. */
export function pickDefaultInputDevice(devices: AudioDeviceItem[]): AudioDeviceItem | undefined {
  if (devices.length === 0) return undefined;
  const physical = devices.filter((device) => !device.is_virtual);
  const candidates = physical.length > 0 ? physical : devices;
  return candidates.find((device) => device.is_default) ?? candidates[0];
}

/** How a microphone is named in the list: with its sound system only where the name is listed more than once. */
function micDeviceLabel(devices: AudioDeviceItem[], dev: AudioDeviceItem): string {
  const rates = Array.isArray(dev.rates) ? dev.rates : [];
  const text = deviceText(dev.name, rates[0], dev.is_default);
  const isListedAgain = devices.some((device) => device !== dev && device.name === dev.name);
  const hasSystem = Boolean(dev.host_api) && dev.host_api !== UNKNOWN_MIC_SYSTEM;
  return isListedAgain && hasSystem ? `[${dev.host_api}] ${text}` : text;
}

/** The list value of a microphone: its name, with the sound system where the name is listed more than once. */
export function micListValue(devices: AudioDeviceItem[], name: string, system: string): string {
  const named = devices.filter((device) => device.name === name);
  if (named.length < 2) return name;
  const chosen = named.find((device) => device.host_api === system) ?? named[0];
  return `${name}${MIC_SYSTEM_SEPARATOR}${chosen.host_api ?? ''}`;
}

/** The name and sound system a value of the microphone list stands for; a plain name has no system. */
export function micOfListValue(value: string): { name: string; system: string } {
  const [name, system = ''] = value.split(MIC_SYSTEM_SEPARATOR);
  return { name, system };
}

/** The entries of the microphone list with the saved one; one that says why while there is none. */
export function micOptionsFor(devices: AudioDeviceItem[], saved: string, read: ReadOutcome, system = ''): MicOption[] {
  const all = devices.map((device) => ({ value: micListValue(devices, device.name, device.host_api ?? ''), label: micDeviceLabel(devices, device) }));
  // Two of one name and one system cannot be told apart: the first stands for both, as when it is opened.
  const listed = all.filter((option, i) => all.findIndex((other) => other.value === option.value) === i);
  const empty = [{ value: '', label: unreadText(read) || 'No microphone found' }];
  return withSavedDevice(listed.length > 0 ? listed : empty, micListValue(devices, saved, system), unlistedReason(read));
}

/** True when the microphone offers only telephone sample rates. */
export function isLowQualityMic(dev: AudioDeviceItem | undefined): boolean {
  const rates = dev?.rates ?? [];
  return rates.length > 0 && Math.max(...rates) <= LOW_QUALITY_MAX_HZ;
}
