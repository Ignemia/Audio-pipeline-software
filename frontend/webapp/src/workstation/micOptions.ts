// Microphone <option> labels shared by the Global Settings modal (#cfg-mic) and the Mic Input popup.
import type { AudioDeviceItem } from '../types/pipeline';

export interface MicOption { value: string; label: string }

// Static #cfg-mic options used while the backend has not reported any input devices.
export const STATIC_MICS: MicOption[] = [
  { value: 'Shure MV7 (USB Audio Device)', label: 'Shure MV7 (USB Audio Device)' },
  { value: 'Focusrite Scarlett 2i2', label: 'Focusrite Scarlett 2i2 (WASAPI Exclusive)' },
  { value: 'Sony INZONE H9', label: 'Sony INZONE H9 Headset Microphone' },
];

export function micDeviceLabel(dev: AudioDeviceItem): string {
  const devRates = Array.isArray(dev.rates) ? dev.rates : Array.isArray(dev.supported_rates) ? dev.supported_rates : [];
  const rates = devRates.length > 0 ? `${(devRates[0] / 1000).toFixed(devRates[0] % 1000 === 0 ? 0 : 1)} kHz` : '48 kHz';
  return `[${dev.host_api}] ${dev.name} (${rates})${dev.is_default ? ' ★' : ''}`;
}

export function micOptionsFor(devices: AudioDeviceItem[]): MicOption[] {
  return devices.length > 0 ? devices.map((d) => ({ value: d.name, label: micDeviceLabel(d) })) : STATIC_MICS;
}
