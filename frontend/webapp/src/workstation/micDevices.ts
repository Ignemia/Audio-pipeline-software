// What the app's list of microphones says about one of them.
import type { AudioDeviceItem } from '../types/pipeline';
import { num } from './apiValues';
import { audioDevices } from './audioDevices';

/** The microphone with this name; undefined when it is not listed. */
function listedMic(name: string): AudioDeviceItem | undefined {
  return audioDevices.inputDevices.find((device) => device.name === name);
}

/** The app's number of a microphone; null when it is not listed. */
export function micDeviceIndex(name: string): number | null {
  return listedMic(name)?.index ?? null;
}

/** The block size that suits a microphone; null when the app names none. */
export function micRecommendedBufferSize(name: string): number | null {
  const rec = num(listedMic(name)?.recommended_buffer_size);
  return rec > 0 ? rec : null;
}

/** The delay of a microphone itself; null when the app names none. */
export function micDefaultLatencyMs(name: string): number | null {
  const lat = num(listedMic(name)?.default_input_latency_ms);
  return lat > 0 ? lat : null;
}
