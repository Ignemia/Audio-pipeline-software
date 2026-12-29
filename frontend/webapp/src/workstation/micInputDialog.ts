// The microphone chosen in the Mic Input dialog: in use at once, and put back by Cancel with its buffer size.
import type { NodeBaseState } from '../types/pipeline';
import { connection } from './connection';
import { micDeviceIndex } from './micDevices';
import { micOfListValue } from './micOptions';
import { syncNodeParams } from './nodeParamQueue';
import { saveGlobalSettingsAndSay, syncGlobalSettings, type GlobalSyncPayload } from './settingsSave';
import { globalState, popup, redrawPopup } from './wsState';

let priorBuffer: string | null = null;
let priorSystem = ''; // the sound system of the microphone Cancel puts back
let wasMicSwitched = false; // in the open dialog; each switch can bring another buffer size

/** The dialog opened: keep the buffer size Cancel puts back. */
export function rememberBuffer(): void {
  priorBuffer = globalState.buffer;
  priorSystem = globalState.micSystem;
  wasMicSwitched = false;
}

/** The buffer size from before is no longer the one to put back. */
export function forgetBuffer(): void {
  priorBuffer = null;
}

/**
 * Settings changed the microphone or the buffer: the Mic Input dialog must not put the old ones back. The
 * result undoes that when the app refuses them; call it once the page shows the old microphone again.
 */
export function adoptInputDevice(newMic: string | null, newSystem = ''): () => void {
  const { tempState, snapshot } = popup;
  if (popup.nodeType !== 'input' || !tempState || !snapshot) return () => {};
  const before = { dev: snapshot.dev, system: priorSystem, buffer: priorBuffer, wasSwitched: wasMicSwitched };
  priorBuffer = null;
  wasMicSwitched = false;
  if (newMic !== null) {
    tempState.dev = newMic;
    snapshot.dev = newMic;
    priorSystem = newSystem;
  }
  return () => {
    if (popup.snapshot !== snapshot) return; // closed, or filled again
    priorBuffer = before.buffer;
    priorSystem = before.system;
    wasMicSwitched ||= before.wasSwitched;
    snapshot.dev = before.dev;
    tempState.dev = globalState.mic;
    redrawPopup();
  };
}

/** Choose a microphone in the Mic Input dialog. */
export function handleInputMicChange(value: string): void {
  const { name, system } = micOfListValue(value);
  if (popup.tempState) popup.tempState.dev = name;
  wasMicSwitched = true;
  void switchMic(name, system, popup.tempState);
}

/** Use a microphone; when the app does not take it, the open dialog shows the one in use again. */
async function switchMic(micName: string, system: string, nodeState: NodeBaseState | null): Promise<boolean> {
  const isTaken = await saveGlobalSettingsAndSay({ mic: micName, input_device_index: micDeviceIndex(micName, system) });
  if (!nodeState || popup.tempState !== nodeState || nodeState.dev !== micName) return isTaken; // closed, or a newer choice
  if (isTaken) void syncNodeParams('input', nodeState, true);
  else if (connection.online) {
    nodeState.dev = globalState.mic;
    redrawPopup();
  }
  return isTaken;
}

/** OK: use the chosen microphone; returns what to save with the node. */
export function takeChosenMic(nodeState: NodeBaseState): GlobalSyncPayload | undefined {
  if (typeof nodeState.dev !== 'string' || !nodeState.dev) return undefined;
  return { mic: nodeState.dev, input_device_index: micDeviceIndex(nodeState.dev, globalState.micSystem) };
}

/** Cancel: put the microphone from before back, with its buffer size. */
export function restoreMic(before: NodeBaseState, nodeState: NodeBaseState): void {
  if (!before.dev || !(wasMicSwitched || before.dev !== nodeState.dev)) return;
  const mic = String(before.dev);
  const buffer = priorBuffer ? parseInt(priorBuffer, 10) : undefined;
  void syncGlobalSettings({ mic, input_device_index: micDeviceIndex(mic, priorSystem), ...(buffer ? { buffer } : {}) });
}
