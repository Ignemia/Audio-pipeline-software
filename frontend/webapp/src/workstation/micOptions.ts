// Microphone <option> labels shared by the Settings tab (#cfg-mic) and the Mic Input popup.
import { APP_SAMPLE_RATE_LABEL } from '../constants/audioConstants';
import { LOW_QUALITY_MAX_HZ } from '../constants/micConstants';
import type { AudioDeviceItem } from '../types/pipeline';

/** One entry of the microphone list. */
export interface MicOption { value: string; label: string }

// Fallback #cfg-mic option used while the backend has not reported any input devices.
export const STATIC_MICS: MicOption[] = [
  { value: '', label: 'No input devices detected' },
];

/** The microphone to start with; a real one before a virtual one. */
export function pickDefaultInputDevice(devices: AudioDeviceItem[]): AudioDeviceItem | undefined {
  if (devices.length === 0) return undefined;
  const physical = devices.filter((d) => !d.is_virtual);
  const candidates = physical.length > 0 ? physical : devices;
  return candidates.find((d) => d.is_default) ?? candidates[0];
}

/** How a microphone is named in the list. */
export function micDeviceLabel(dev: AudioDeviceItem): string {
  const devRates = Array.isArray(dev.rates) ? dev.rates : Array.isArray(dev.supported_rates) ? dev.supported_rates : [];
  const rates = devRates.length > 0 ? `${(devRates[0] / 1000).toFixed(devRates[0] % 1000 === 0 ? 0 : 1)} kHz` : APP_SAMPLE_RATE_LABEL;
  return `[${dev.host_api}] ${dev.name} (${rates})${dev.is_default ? ' ★' : ''}`;
}

/** The entries of the microphone list; examples while the app lists none. */
export function micOptionsFor(devices: AudioDeviceItem[]): MicOption[] {
  return devices.length > 0 ? devices.map((d) => ({ value: d.name, label: micDeviceLabel(d) })) : STATIC_MICS;
}

/** True when the microphone offers only telephone sample rates. */
export function isLowQualityMic(dev: AudioDeviceItem | undefined): boolean {
  const rates = dev?.supported_rates ?? dev?.rates ?? [];
  return rates.length > 0 && Math.max(...rates) <= LOW_QUALITY_MAX_HZ;
}
