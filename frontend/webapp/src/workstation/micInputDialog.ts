// The microphone chosen in the Mic Input dialog: in use at once, and put back by Cancel with its buffer size.
import type { NodeBaseState } from '../types/pipeline';
import { micDeviceIndex } from './micDevices';
import { syncNodeParams } from './nodeParamQueue';
import { saveGlobalSettingsAndSay, syncGlobalSettings, type GlobalSyncPayload } from './settingsSave';
import { adoptMicrophone, globalState, popup } from './wsState';
import { adoptBufferSize } from './wsTransport';

let priorBuffer: string | null = null;
let wasMicSwitched = false; // in the open dialog; each switch can bring another buffer size

/** The dialog opened: keep the buffer size Cancel puts back. */
export function rememberBuffer(): void {
  priorBuffer = globalState.buffer;
  wasMicSwitched = false;
}

/** The buffer size from before is no longer the one to put back. */
export function forgetBuffer(): void {
  priorBuffer = null;
}

/** Settings saved another microphone or buffer: the Mic Input dialog must not put the old ones back. */
export function adoptInputDevice(newMic: string | null): boolean {
  if (popup.nodeType !== 'input' || !popup.tempState || !popup.snapshot) return false;
  priorBuffer = null;
  wasMicSwitched = false;
  if (newMic !== null) {
    popup.tempState.dev = newMic;
    popup.snapshot.dev = newMic;
  }
  return true;
}

/** Choose a microphone in the Mic Input dialog. */
export function handleInputMicChange(micName: string): void {
  if (popup.tempState) popup.tempState.dev = micName;
  wasMicSwitched = true;
  adoptMicrophone(micName);
  void saveGlobalSettingsAndSay({ mic: micName, input_device_index: micDeviceIndex(micName) });
  if (popup.tempState) void syncNodeParams('input', popup.tempState, true);
}

/** OK: use the chosen microphone; returns what to save with the node. */
export function takeChosenMic(nodeState: NodeBaseState): GlobalSyncPayload {
  if (typeof nodeState.dev !== 'string' || !nodeState.dev) return {};
  adoptMicrophone(nodeState.dev);
  return { mic: nodeState.dev, input_device_index: micDeviceIndex(nodeState.dev) };
}

/** Cancel: put the microphone from before back, with its buffer size. */
export function restoreMic(before: NodeBaseState, nodeState: NodeBaseState): void {
  if (!before.dev || !(wasMicSwitched || before.dev !== nodeState.dev)) return;
  const mic = String(before.dev);
  adoptMicrophone(mic);
  const buffer = priorBuffer ? parseInt(priorBuffer, 10) : undefined;
  if (buffer) adoptBufferSize(buffer);
  void syncGlobalSettings({ mic, input_device_index: micDeviceIndex(mic), ...(buffer ? { buffer } : {}) });
}
