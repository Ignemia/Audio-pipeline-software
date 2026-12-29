// The microphone chosen in the Mic Input dialog: in use at once, and put back by Cancel with its buffer size.
import type { NodeBaseState } from '../types/pipeline';
import { connection } from './connection';
import { micDeviceIndex } from './micDevices';
import { syncNodeParams } from './nodeParamQueue';
import { saveGlobalSettingsAndSay, syncGlobalSettings, type GlobalSyncPayload } from './settingsSave';
import { globalState, popup, redrawPopup } from './wsState';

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
  void switchMic(micName, popup.tempState);
}

/** Use a microphone; when the app does not take it, the open dialog shows the one in use again. */
async function switchMic(micName: string, nodeState: NodeBaseState | null): Promise<boolean> {
  const isTaken = await saveGlobalSettingsAndSay({ mic: micName, input_device_index: micDeviceIndex(micName) });
  if (!nodeState || popup.tempState !== nodeState || nodeState.dev !== micName) return isTaken; // closed, or a newer choice
  if (isTaken) void syncNodeParams('input', nodeState, true);
  else if (connection.online) {
    nodeState.dev = globalState.mic;
    redrawPopup();
  }
  return isTaken;
}

/** OK: use the chosen microphone; returns what to save with the node. */
export function takeChosenMic(nodeState: NodeBaseState): GlobalSyncPayload {
  if (typeof nodeState.dev !== 'string' || !nodeState.dev) return {};
  return { mic: nodeState.dev, input_device_index: micDeviceIndex(nodeState.dev) };
}

/** Cancel: put the microphone from before back, with its buffer size. */
export function restoreMic(before: NodeBaseState, nodeState: NodeBaseState): void {
  if (!before.dev || !(wasMicSwitched || before.dev !== nodeState.dev)) return;
  const mic = String(before.dev);
  const buffer = priorBuffer ? parseInt(priorBuffer, 10) : undefined;
  void syncGlobalSettings({ mic, input_device_index: micDeviceIndex(mic), ...(buffer ? { buffer } : {}) });
}
