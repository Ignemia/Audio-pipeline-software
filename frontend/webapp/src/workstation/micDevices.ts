// What the app's list of microphones says about one of them.
import type { AudioDeviceItem } from '../types/pipeline';
import { num } from './apiValues';
import { audioDevices } from './audioDevices';

/**
 * The microphone with this name; without WASAPI there is one per sound system, and `system` says which.
 * undefined when it is not listed, or when the sound system does not say which one is meant.
 */
function listedMic(name: string, system: string): AudioDeviceItem | undefined {
  const named = audioDevices.inputDevices.filter((device) => device.name === name);
  return named.length === 1 ? named[0] : named.find((device) => device.host_api === system);
}

/** The app's number of a microphone; null when the list does not say which, then the app goes by the name. */
export function micDeviceIndex(name: string, system = ''): number | null {
  return listedMic(name, system)?.index ?? null;
}

/** The sound system of the microphone with this number; empty when it is not listed. */
export function micSystemOf(index: number): string {
  return audioDevices.inputDevices.find((device) => device.index === index)?.host_api ?? '';
}

/** The block size that suits a microphone; null when the app names none. */
export function micRecommendedBufferSize(name: string, system = ''): number | null {
  const rec = num(listedMic(name, system)?.recommended_buffer_size);
  return rec > 0 ? rec : null;
}

/** The delay of a microphone itself; null when the app names none. */
export function micDefaultLatencyMs(name: string, system = ''): number | null {
  const lat = num(listedMic(name, system)?.default_input_latency_ms);
  return lat > 0 ? lat : null;
}
