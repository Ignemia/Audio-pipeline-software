// Whether the chosen virtual input takes the voice: what is wrong while it does not, and a message when that changes.
import { TOAST_VIRTUAL_INPUT_LOST_MS } from '../constants/toastConstants';
import type { SinkStatus } from '../types/outputRouting';
import { showToast } from './toast';

let runningInput = ''; // the virtual input that took the voice at the last look; empty for none
let lostInput = ''; // the one whose loss was told and that is not back yet

/** True when a virtual input is chosen and does not take the voice. */
function isLost(device: string, sink: SinkStatus | null): boolean {
  return device !== '' && (sink?.state === 'error' || sink?.state === 'missing');
}

/** Says that others do not hear the user, and what to do. */
function lossSentence(device: string): string {
  return `Others do not hear you: the virtual input "${device}" does not run. Connect it again or choose another one under Virtual Output.`;
}

/** What is wrong with the chosen virtual input, line by line; empty when it runs or none is chosen. */
export function virtualInputProblem(device: string, sink: SinkStatus | null): string[] {
  return isLost(device, sink) ? [lossSentence(device), sink?.message ?? ''].filter(Boolean) : [];
}

/** Remember the state without a message: at the start, after a restart and after a change by the user. */
export function takeVirtualInput(device: string, sink: SinkStatus | null): boolean {
  const isRunning = sink?.state === 'streaming';
  runningInput = isRunning ? device : '';
  if (isRunning || device !== lostInput) lostInput = '';
  return isRunning;
}

/** Say when the chosen virtual input stops by itself and when it runs again. */
export function noteVirtualInput(device: string, sink: SinkStatus | null): boolean {
  if (isLost(device, sink) && device === runningInput) {
    lostInput = device;
    showToast(lossSentence(device), 'error', TOAST_VIRTUAL_INPUT_LOST_MS);
  } else if (sink?.state === 'streaming' && device !== '' && device === lostInput) {
    showToast(`The virtual input "${device}" runs again, so others can hear you.`, 'success');
  }
  return takeVirtualInput(device, sink);
}
