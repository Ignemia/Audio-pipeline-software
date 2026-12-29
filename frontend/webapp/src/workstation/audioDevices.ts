// The microphones and speakers the app lists. Only this module changes them.
import { reactive } from 'vue';
import type { AudioDeviceItem } from '../types/pipeline';
import { text } from './apiValues';

export const audioDevices = reactive({
  inputDevices: [] as AudioDeviceItem[],
  playbackOutputs: [] as AudioDeviceItem[],
  playbackProblem: '', // why the speakers could not be listed
});

/** Take the lists of an answer over; a list the answer does not carry stays. */
export function takeAudioDevices(data: Record<string, unknown>): void {
  audioDevices.playbackProblem = text(data.playback_problem);
  if (Array.isArray(data.playback_outputs)) audioDevices.playbackOutputs = data.playback_outputs as AudioDeviceItem[];
  if (Array.isArray(data.inputs)) audioDevices.inputDevices = data.inputs as AudioDeviceItem[];
}
