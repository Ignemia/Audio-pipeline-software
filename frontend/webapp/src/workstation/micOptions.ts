// Microphone <option> labels shared by the Global Settings modal (#cfg-mic) and the Mic Input popup.
import type { AudioDeviceItem } from '../types/pipeline';

export interface MicOption { value: string; label: string }

// Fallback #cfg-mic option used while the backend has not reported any input devices.
export const STATIC_MICS: MicOption[] = [
  { value: '', label: 'No input devices detected' },
];

export function pickDefaultInputDevice(devices: AudioDeviceItem[]): AudioDeviceItem | undefined {
  if (devices.length === 0) return undefined;
  const physical = devices.filter((d) => !d.is_virtual);
  const candidates = physical.length > 0 ? physical : devices;
  return candidates.find((d) => d.is_default) ?? candidates[0];
}

export function micDeviceLabel(dev: AudioDeviceItem): string {
  const devRates = Array.isArray(dev.rates) ? dev.rates : Array.isArray(dev.supported_rates) ? dev.supported_rates : [];
  const rates = devRates.length > 0 ? `${(devRates[0] / 1000).toFixed(devRates[0] % 1000 === 0 ? 0 : 1)} kHz` : '48 kHz';
  return `[${dev.host_api}] ${dev.name} (${rates})${dev.is_default ? ' ★' : ''}`;
}

export function micOptionsFor(devices: AudioDeviceItem[]): MicOption[] {
  return devices.length > 0 ? devices.map((d) => ({ value: d.name, label: micDeviceLabel(d) })) : STATIC_MICS;
}

export const LOW_QUALITY_MIC_HINT =
  'This microphone only delivers telephone quality. Bluetooth headsets do that during calls. A wired or USB microphone, or the one of your webcam, sounds much better.';
const LOW_QUALITY_MAX_HZ = 24000;

/** True when the microphone offers only telephone sample rates. */
export function isLowQualityMic(dev: AudioDeviceItem | undefined): boolean {
  const rates = dev?.supported_rates ?? dev?.rates ?? [];
  return rates.length > 0 && Math.max(...rates) <= LOW_QUALITY_MAX_HZ;
}
