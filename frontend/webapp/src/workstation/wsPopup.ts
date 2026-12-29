// Node popup controller: open, apply and cancel with snapshot, Basic and Advanced mode, presets,
// bypass, toggle chips, echo canceller, compressor and limiter macro handlers, help popover.
import type { HelpKey } from '../constants/clarifications';
import { DEFAULT_SPEAKER_ID, NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { clampNumber } from '../../../shared/src/types/common.ts';
import { NODE_PRESETS } from '../constants/nodePresets';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import { AecMacroUiConstants } from '../constants/aecMacroUiConstants.ts';
import { CompressorMacroUiMapper } from './compressorMacroUiMapper.ts';
import { reactionTiming } from './limiterReaction.ts';
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import { LimiterUiConstants } from '../constants/limiterUiConstants.ts';
import type { ConfigMode, NodeBaseState, NodeId } from '../types/pipeline';
import { enterPopupAudition, restoreGeneralMonitor } from './wsAudition';
import { micDeviceIndex } from './micDevices';
import { showToast } from './toast';
import { loadEqLibrary } from './eqPresetStore';
import {
  cancelNodePreview, markPresetCustom, refreshEqResponse, saveGlobalSettingsAndSay, scheduleNodePreview,
  syncGlobalSettings, syncLoopbackDevice, syncNodeParams,
} from './wsSync';
import { adoptMicrophone, bridge, deepCopy, globalState, isNodeLocked, nodeStates, popup, ui } from './wsState';
import { adoptBufferSize, burstPlayer } from './wsTransport';

let inputPopupPriorBuffer: string | null = null;
let wasMicSwitched = false; // in the open dialog; each switch can bring another buffer size

/** Close the help box. */
export function closeHelp(): void {
  ui.help = null;
}

/** Open the help of a setting beside its button. */
export function showHelp(ev: MouseEvent, key: HelpKey): void {
  ev.stopPropagation();
  closeHelp();
  const target = ev.currentTarget as HTMLElement | null;
  if (!target) return;
  const { left, top, bottom } = target.getBoundingClientRect();
  ui.help = { key, anchor: { left, top, bottom } };
}

/** Draw the dialog's body again. */
function rerender(): void {
  popup.renderKey += 1;
}

/** Switch the dialog between Basic and Advanced. */
export function setNodeConfigMode(mode: ConfigMode): void {
  closeHelp();
  popup.configMode = mode;
  if (popup.tempState) popup.tempState.mode = mode;
  if (popup.nodeType && popup.tempState) {
    rerender();
    scheduleNodePreview(popup.nodeType, popup.tempState);
  }
}

/** Set the echo canceller's values from its Basic strength. */
export function applyAecBasicMacros(nodeState: NodeBaseState): boolean {
  const pct = clampNumber(Number(nodeState.aecStrength ?? AecMacroUiConstants.DEFAULT_STRENGTH_PCT), 0, 100);
  nodeState.aecStrength = pct;
  if (pct <= 0) {
    nodeState.stepSize = AecMacroUiConstants.STEP_SIZE_BASE;
    nodeState.resDepthDb = 0;
    nodeState.dtdSensitivity = AecMacroUiConstants.DTD_BASE;
  } else {
    const frac = pct / 100.0;
    nodeState.stepSize = Math.round((AecMacroUiConstants.STEP_SIZE_BASE + AecMacroUiConstants.STEP_SIZE_SPAN * frac) * 10000) / 10000;
    nodeState.resDepthDb = Math.round(AecMacroUiConstants.RES_DEPTH_SPAN_DB * frac * 100) / 100;
    nodeState.dtdSensitivity = Math.round((AecMacroUiConstants.DTD_BASE + AecMacroUiConstants.DTD_SPAN * frac) * 10000) / 10000;
  }
  return true;
}

/** Take the strength of the slider. */
export function handleAecStrengthInput(rawVal: string): void {
  const nodeState = popup.tempState;
  if (!nodeState) return;
  nodeState.aecStrength = clampNumber(parseFloat(rawVal), 0, 100);
  if (popup.configMode !== 'adv') applyAecBasicMacros(nodeState);
}

/** The switches of one dialog that still wait for an answer. */
interface ToggleQueue {
  tail: Promise<void>;
  open: number;
  cancelled: boolean;
  waiting: Map<string, number>;
  accepted: Map<string, unknown>;
}

const toggleQueues = new WeakMap<NodeBaseState, ToggleQueue>();

/** Popup state for one request: this toggle's value, and the accepted one for every other waiting key. */
function stateForToggle(nodeState: NodeBaseState, key: string, value: unknown, queue: ToggleQueue): NodeBaseState {
  const body = deepCopy(nodeState);
  for (const [waitingKey, count] of queue.waiting) {
    if (count > 0) body[waitingKey] = queue.accepted.get(waitingKey);
  }
  body[key] = value;
  return body;
}

/**
 * Every PUT sends the whole popup state, so a value the backend rejected must not stay in it: it
 * would make every later edit and Apply fail too. Toggles are therefore sent one at a time, and a
 * rejection undoes only its own toggle (KD-038, KD-048).
 */
async function sendToggle(type: NodeId, nodeState: NodeBaseState, key: string, value: unknown, queue: ToggleQueue): Promise<void> {
  const ok = queue.cancelled || (await syncNodeParams(type, stateForToggle(nodeState, key, value, queue), true));
  const left = (queue.waiting.get(key) ?? 1) - 1;
  queue.waiting.set(key, left);
  queue.open -= 1;
  if (ok) {
    queue.accepted.set(key, value);
    return;
  }
  if (!bridge.online) return;
  if (left === 0 && nodeState[key] === value) {
    const accepted = queue.accepted.get(key);
    if (accepted === undefined) delete nodeState[key];
    else nodeState[key] = accepted;
  }
  if (popup.tempState !== nodeState) return;
  rerender();
  // Slider edits made meanwhile were sent together with the rejected value: send them again.
  if (queue.open === 0) scheduleNodePreview(type, nodeState);
}

/** Set a switch and send it after those before it. */
function queueToggle(type: NodeId, nodeState: NodeBaseState, key: string, value: unknown): void {
  const queue = toggleQueues.get(nodeState) ?? {
    tail: Promise.resolve(),
    open: 0,
    cancelled: false,
    waiting: new Map<string, number>(),
    accepted: new Map<string, unknown>(),
  };
  toggleQueues.set(nodeState, queue);
  const waiting = queue.waiting.get(key) ?? 0;
  if (waiting === 0) queue.accepted.set(key, nodeState[key]);
  queue.waiting.set(key, waiting + 1);
  queue.open += 1;
  nodeState[key] = value;
  queue.tail = queue.tail.then(() => sendToggle(type, nodeState, key, value, queue));
}

/** Run action once no toggle of this popup state is open, counting those clicked while waiting (KD-058). */
function whenTogglesSettled(nodeState: NodeBaseState | null, action: () => void): void {
  const queue = nodeState ? toggleQueues.get(nodeState) : undefined;
  if (!queue || queue.open === 0) action();
  else void queue.tail.then(() => whenTogglesSettled(nodeState, action));
}

/** A choice made in the dialog. */
export function applyPopupToggle(key: string, value: unknown): boolean {
  const nodeState = popup.tempState;
  if (!nodeState) return false;
  if (popup.nodeType) queueToggle(popup.nodeType, nodeState, key, value);
  else nodeState[key] = value;
  setNodeConfigMode(popup.configMode); // draws the dialog again
  if (popup.nodeType) {
    cancelNodePreview();
    if (popup.nodeType === 'aec' && key === 'cancelSpeakerLoop') {
      // In the basic view a strength of zero switches the canceller off.
      const strength = Number(nodeState.aecStrength ?? AecMacroUiConstants.DEFAULT_STRENGTH_PCT);
      const isOffByStrength = popup.configMode !== 'adv' && strength <= 0;
      void syncLoopbackDevice(String(nodeState.refDevice || DEFAULT_SPEAKER_ID), Boolean(value) && !isOffByStrength);
    }
  }
  return true;
}

/** Fill the dialog with a preset of the node. */
export function applyNodePreset(presetKey: string): void {
  const type = popup.nodeType;
  const nodeState = popup.tempState;
  if (!type || !nodeState || !NODE_PRESETS[type]) return;
  const preset = NODE_PRESETS[type][presetKey];
  if (!preset) return;
  nodeState._activePreset = presetKey;
  Object.assign(nodeState, deepCopy(preset.values));
  rerender();
  scheduleNodePreview(type, nodeState);
}

/** A value changed by hand: no preset is chosen any more. */
export function clearPresetSelection(): void {
  if (popup.tempState) popup.tempState._activePreset = null;
}

/** Fill the compressor's Basic values that are not set yet. */
export function deriveCompSimpleFromDsp(nodeState: NodeBaseState): void {
  if (nodeState.whisperBoost === undefined) nodeState.whisperBoost = CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB;
  if (nodeState.yellTame === undefined) nodeState.yellTame = CompressorMacroUiMapper.yellTameFromRatio(Number(nodeState.ratio ?? CompressorUiConstants.DEFAULT_RATIO));
  if (nodeState.targetVol === undefined) nodeState.targetVol = CompressorUiConstants.DEFAULT_TARGET_VOL_DB;
}

/** Set the compressor's values from the Basic ones. */
function applyCompSimpleMacros(nodeState: NodeBaseState): void {
  const resolved = CompressorMacroUiMapper.resolveBasic(
    Number(nodeState.whisperBoost ?? CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB),
    Number(nodeState.yellTame ?? CompressorUiConstants.DEFAULT_YELL_TAME_PCT),
    Number(nodeState.targetVol ?? CompressorUiConstants.DEFAULT_TARGET_VOL_DB),
    Number(nodeState.knee ?? CompressorUiConstants.DEFAULT_KNEE_DB),
    Number(nodeState.release ?? CompressorUiConstants.DEFAULT_RELEASE_MS)
  );
  nodeState.thresh = resolved.thresh;
  nodeState.ratio = resolved.ratio;
  nodeState.attack = resolved.attack;
  nodeState.makeup = resolved.makeup;
}

/** Take one Basic value of the compressor. */
export function handleCompMacro(key: 'whisperBoost' | 'yellTame' | 'targetVol', val: string | number): void {
  const nodeState = popup.tempState;
  if (!nodeState) return;
  nodeState[key] = parseFloat(String(val));
  applyCompSimpleMacros(nodeState);
  clearPresetSelection();
}

/** Take the limiter's highest level. */
export function handleLimiterCeiling(val: string | number): boolean {
  const nodeState = popup.tempState;
  if (!nodeState) return false;
  nodeState.ceiling = parseFloat(String(val));
  clearPresetSelection();
  return true;
}

/** Choose how fast the limiter reacts. */
export function setLimiterReaction(mode: string): boolean {
  const nodeState = popup.tempState;
  if (!nodeState) return false;
  const nextMode = mode === LimiterUiConstants.REACTION_SMOOTH ? LimiterUiConstants.REACTION_SMOOTH : LimiterUiConstants.REACTION_FAST;
  const timing = reactionTiming(nextMode);
  nodeState.release = timing.release;
  nodeState.lookahead = timing.lookahead;
  nodeState.holdMs = timing.holdMs;
  return applyPopupToggle('reactionMode', nextMode);
}

/** Open the settings of a node. */
export function openNodePopup(type: NodeId): void {
  if (ui.justDraggedNode) return;
  if (isNodeLocked(type)) {
    showToast(LOCKED_NODE_TEXT.refusal(type), 'error');
    return;
  }
  closeHelp();
  ui.selectedNodeId = type;
  popup.nodeType = type;
  popup.snapshot = deepCopy(nodeStates[type]);
  inputPopupPriorBuffer = type === 'input' ? globalState.buffer : null;
  wasMicSwitched = false;
  const temp = deepCopy(nodeStates[type]);
  popup.configMode = (nodeStates[type].mode as ConfigMode) || globalState.appMode;
  temp.mode = popup.configMode;
  popup.tempState = temp;
  enterPopupAudition(type);
  if (type === 'eq') {
    void refreshEqResponse();
    void loadEqLibrary();
  }
  rerender();
}

/** Turn the node on or off inside the dialog. */
export function togglePopupBypass(): void {
  if (!popup.tempState) return;
  popup.tempState.bypassed = !popup.tempState.bypassed;
  scheduleNodePreview(popup.nodeType, popup.tempState);
}

/** Title of the open dialog. */
export function popupTitle(): string {
  return popup.nodeType ? `${NODE_CATALOG_META[popup.nodeType].title} Settings` : 'Node Settings';
}

/** Close the dialog and go back to the general monitor. */
function closeNodeModal(): void {
  if (burstPlayer.isPlaying()) void burstPlayer.stop();
  ui.selectedNodeId = null;
  popup.nodeType = null;
  popup.tempState = null;
  popup.snapshot = null;
  restoreGeneralMonitor();
}

/** Forget what the open dialog was still going to send. */
function dropWaitingSends(): void {
  cancelNodePreview();
  const queue = popup.tempState ? toggleQueues.get(popup.tempState) : undefined;
  if (queue) queue.cancelled = true;
  inputPopupPriorBuffer = null;
}

/** Settings replaced every node's values: a dialog that holds the old ones closes and sends nothing. */
export function closeReplacedNodePopup(): boolean {
  if (!popup.nodeType) return false;
  dropWaitingSends();
  closeNodeModal();
  return true;
}

/** The app restarted: an open dialog stays on its tab and takes the new process's values. */
export function refillNodePopup(): boolean {
  const type = popup.nodeType;
  if (!type) return false;
  dropWaitingSends();
  popup.snapshot = deepCopy(nodeStates[type]);
  popup.tempState = { ...deepCopy(nodeStates[type]), mode: popup.configMode };
  if (type === 'eq') {
    void refreshEqResponse();
    void loadEqLibrary();
  }
  rerender();
  return true;
}

/** Settings saved another detail level for every node: the dialog and what Cancel restores take it too. */
export function adoptDetailLevel(mode: ConfigMode): boolean {
  if (!popup.tempState || !popup.snapshot) return false;
  popup.configMode = mode;
  popup.tempState.mode = mode;
  popup.snapshot.mode = mode;
  return true;
}

/** Settings saved another microphone or buffer: the Mic Input dialog must not put the old ones back. */
export function adoptInputDevice(newMic: string | null): boolean {
  if (popup.nodeType !== 'input' || !popup.tempState || !popup.snapshot) return false;
  inputPopupPriorBuffer = null;
  wasMicSwitched = false;
  if (newMic !== null) {
    popup.tempState.dev = newMic;
    popup.snapshot.dev = newMic;
  }
  return true;
}

/** OK in the dialog. */
export function applyNodePopup(): void {
  closeHelp();
  const nodeState = popup.tempState;
  // A toggle the backend refuses must not be saved, so wait for open replies (KD-048).
  whenTogglesSettled(nodeState, () => {
    if (nodeState && popup.tempState === nodeState) commitNodePopup();
  });
}

/** Save what the dialog holds and close it. */
function commitNodePopup(): void {
  const type = popup.nodeType;
  const nodeState = popup.tempState;
  if (!type || !nodeState) return;
  cancelNodePreview();
  nodeStates[type] = deepCopy(nodeState);
  void syncNodeParams(type, nodeState, false);
  if (type === 'input' && typeof nodeState.dev === 'string' && nodeState.dev) {
    adoptMicrophone(nodeState.dev);
    markPresetCustom({ mic: nodeState.dev, input_device_index: micDeviceIndex(nodeState.dev) });
  } else {
    markPresetCustom();
  }
  closeNodeModal();
}

/** Cancel: put the values from before back. */
export function cancelNodePopup(): void {
  closeHelp();
  const type = popup.nodeType;
  const snap = popup.snapshot;
  const nodeState = popup.tempState;
  cancelNodePreview();
  if (type && snap) {
    const queue = nodeState ? toggleQueues.get(nodeState) : undefined;
    if (queue) queue.cancelled = true;
    void syncNodeParams(type, snap, true);
    if (type === 'input' && nodeState && snap.dev && (wasMicSwitched || snap.dev !== nodeState.dev)) {
      adoptMicrophone(String(snap.dev));
      const restoreBuf = inputPopupPriorBuffer ? parseInt(inputPopupPriorBuffer, 10) : undefined;
      if (restoreBuf) adoptBufferSize(restoreBuf);
      void syncGlobalSettings({
        mic: String(snap.dev),
        input_device_index: micDeviceIndex(String(snap.dev)),
        ...(restoreBuf ? { buffer: restoreBuf } : {}),
      });
    }
  }
  inputPopupPriorBuffer = null;
  if (type) closeNodeModal();
}

/** Choose a microphone in the Mic Input dialog. */
export function handleInputMicChange(micName: string): void {
  if (popup.tempState) popup.tempState.dev = micName;
  wasMicSwitched = true;
  adoptMicrophone(micName);
  void saveGlobalSettingsAndSay({ mic: micName, input_device_index: micDeviceIndex(micName) });
  if (popup.tempState) void syncNodeParams('input', popup.tempState, true);
}

/** A value of the dialog changed: let the app preview it. */
export function onPopupBodyMutated(): void {
  if (bridge.online && popup.nodeType && popup.tempState) scheduleNodePreview(popup.nodeType, popup.tempState);
}
