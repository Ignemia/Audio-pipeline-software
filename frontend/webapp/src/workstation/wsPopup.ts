// Node popup controller: open, apply and cancel with snapshot, Basic and Advanced mode, presets,
// bypass, toggle chips, echo canceller, compressor and limiter macro handlers, help popover.
import { DEFAULT_SPEAKER_ID, NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { NODE_PRESETS } from '../constants/nodePresets';
import { AecMacroUiConstants, CompressorMacroUiMapper, CompressorUiConstants, LimiterUiConstants } from '../constants/dspUiConstants';
import type { ConfigMode, NodeBaseState, NodeId } from '../types/pipeline';
import { enterPopupAudition, restoreGeneralMonitor } from './wsAudition';
import { micDeviceIndex, showToast } from './wsBridge';
import { loadEqLibrary } from './eqPresetStore';
import { cancelNodePreview, refreshEqResponse, scheduleNodePreview, syncGlobalSettings, syncLoopbackDevice, syncNodeParams } from './wsSync';
import { bridge, deepCopy, globalState, isNodeLocked, nodeStates, popup, ui } from './wsState';
import { burstPlayer, player } from './wsTransport';

let inputPopupPriorBuffer: string | null = null;

/** Close the help box. */
export function closeHelp(): void {
  ui.help = null;
}

/** Open the help of a setting beside its button. */
export function showHelp(ev: MouseEvent, key: string): void {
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
export function applyAecBasicMacros(s: NodeBaseState): boolean {
  const pct = Math.max(0, Math.min(100, Number(s.aecStrength ?? AecMacroUiConstants.DEFAULT_STRENGTH_PCT)));
  s.aecStrength = pct;
  if (pct <= 0) {
    s.stepSize = AecMacroUiConstants.STEP_SIZE_BASE;
    s.resDepthDb = 0;
    s.dtdSensitivity = AecMacroUiConstants.DTD_BASE;
  } else {
    const frac = pct / 100.0;
    s.stepSize = Math.round((AecMacroUiConstants.STEP_SIZE_BASE + AecMacroUiConstants.STEP_SIZE_SPAN * frac) * 10000) / 10000;
    s.resDepthDb = Math.round(AecMacroUiConstants.RES_DEPTH_SPAN_DB * frac * 100) / 100;
    s.dtdSensitivity = Math.round((AecMacroUiConstants.DTD_BASE + AecMacroUiConstants.DTD_SPAN * frac) * 10000) / 10000;
  }
  return true;
}

/** Take the strength of the slider. */
export function handleAecStrengthInput(rawVal: string): void {
  const s = popup.tempState;
  if (!s) return;
  s.aecStrength = Math.max(0, Math.min(100, parseFloat(rawVal) || 0));
  if (popup.configMode !== 'adv') applyAecBasicMacros(s);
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
function stateForToggle(s: NodeBaseState, key: string, value: unknown, queue: ToggleQueue): NodeBaseState {
  const body = deepCopy(s);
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
async function sendToggle(type: NodeId, s: NodeBaseState, key: string, value: unknown, queue: ToggleQueue): Promise<void> {
  const ok = queue.cancelled || (await syncNodeParams(type, stateForToggle(s, key, value, queue), true));
  const left = (queue.waiting.get(key) ?? 1) - 1;
  queue.waiting.set(key, left);
  queue.open -= 1;
  if (ok) {
    queue.accepted.set(key, value);
    return;
  }
  if (!bridge.online) return;
  if (left === 0 && s[key] === value) {
    const accepted = queue.accepted.get(key);
    if (accepted === undefined) delete s[key];
    else s[key] = accepted;
  }
  if (popup.tempState !== s) return;
  rerender();
  // Slider edits made meanwhile were sent together with the rejected value: send them again.
  if (queue.open === 0) scheduleNodePreview(type, s);
}

/** Set a switch and send it after those before it. */
function queueToggle(type: NodeId, s: NodeBaseState, key: string, value: unknown): void {
  const queue = toggleQueues.get(s) ?? {
    tail: Promise.resolve(),
    open: 0,
    cancelled: false,
    waiting: new Map<string, number>(),
    accepted: new Map<string, unknown>(),
  };
  toggleQueues.set(s, queue);
  const waiting = queue.waiting.get(key) ?? 0;
  if (waiting === 0) queue.accepted.set(key, s[key]);
  queue.waiting.set(key, waiting + 1);
  queue.open += 1;
  s[key] = value;
  queue.tail = queue.tail.then(() => sendToggle(type, s, key, value, queue));
}

/** Run action once no toggle of this popup state is open, counting those clicked while waiting (KD-058). */
function whenTogglesSettled(s: NodeBaseState | null, action: () => void): void {
  const queue = s ? toggleQueues.get(s) : undefined;
  if (!queue || queue.open === 0) action();
  else void queue.tail.then(() => whenTogglesSettled(s, action));
}

/** A choice made in the dialog. */
export function applyPopupToggle(key: string, value: unknown): boolean {
  const s = popup.tempState;
  if (!s) return false;
  if (popup.nodeType) queueToggle(popup.nodeType, s, key, value);
  else s[key] = value;
  setNodeConfigMode(popup.configMode); // draws the dialog again
  if (popup.nodeType) {
    cancelNodePreview();
    if (popup.nodeType === 'aec' && key === 'cancelSpeakerLoop') {
      const effectiveOn = Boolean(value) && !(popup.configMode !== 'adv' && Number(s.aecStrength ?? AecMacroUiConstants.DEFAULT_STRENGTH_PCT) <= 0);
      void syncLoopbackDevice(String(s.refDevice || DEFAULT_SPEAKER_ID), effectiveOn);
    }
  }
  return true;
}

/** Fill the dialog with a preset of the node. */
export function applyNodePreset(presetKey: string): void {
  const type = popup.nodeType;
  const s = popup.tempState;
  if (!type || !s || !NODE_PRESETS[type]) return;
  const p = NODE_PRESETS[type][presetKey];
  if (!p) return;
  s._activePreset = presetKey;
  Object.assign(s, deepCopy(p.values));
  rerender();
  scheduleNodePreview(type, s);
}

/** A value changed by hand: no preset is chosen any more. */
export function clearPresetSelection(): void {
  if (popup.tempState) popup.tempState._activePreset = null;
}

/** Fill the compressor's Basic values that are not set yet. */
export function deriveCompSimpleFromDsp(s: NodeBaseState): void {
  if (s.whisperBoost === undefined) s.whisperBoost = CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB;
  if (s.yellTame === undefined) s.yellTame = CompressorMacroUiMapper.yellTameFromRatio(Number(s.ratio ?? CompressorUiConstants.DEFAULT_RATIO));
  if (s.targetVol === undefined) s.targetVol = CompressorUiConstants.DEFAULT_TARGET_VOL_DB;
}

/** Set the compressor's values from the Basic ones. */
function applyCompSimpleMacros(s: NodeBaseState): void {
  const resolved = CompressorMacroUiMapper.resolveBasic(
    Number(s.whisperBoost ?? CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB),
    Number(s.yellTame ?? CompressorUiConstants.DEFAULT_YELL_TAME_PCT),
    Number(s.targetVol ?? CompressorUiConstants.DEFAULT_TARGET_VOL_DB),
    Number(s.knee ?? CompressorUiConstants.DEFAULT_KNEE_DB),
    Number(s.release ?? CompressorUiConstants.DEFAULT_RELEASE_MS)
  );
  s.thresh = resolved.thresh;
  s.ratio = resolved.ratio;
  s.attack = resolved.attack;
  s.makeup = resolved.makeup;
}

/** Take one Basic value of the compressor. */
export function handleCompMacro(key: 'whisperBoost' | 'yellTame' | 'targetVol', val: string | number): void {
  const s = popup.tempState;
  if (!s) return;
  s[key] = parseFloat(String(val));
  applyCompSimpleMacros(s);
  clearPresetSelection();
}

/** Take the limiter's highest level. */
export function handleLimiterCeiling(val: string | number): boolean {
  const s = popup.tempState;
  if (!s) return false;
  s.ceiling = parseFloat(String(val));
  clearPresetSelection();
  return true;
}

/** Choose how fast the limiter reacts. */
export function setLimiterReaction(mode: string): boolean {
  const s = popup.tempState;
  if (!s) return false;
  const nextMode = mode === LimiterUiConstants.REACTION_SMOOTH ? LimiterUiConstants.REACTION_SMOOTH : LimiterUiConstants.REACTION_FAST;
  const timing = LimiterUiConstants.reactionTiming(nextMode);
  s.release = timing.release;
  s.lookahead = timing.lookahead;
  s.holdMs = timing.holdMs;
  return applyPopupToggle('reactionMode', nextMode);
}

/** Open the settings of a node. */
export function openNodePopup(type: NodeId): void {
  if (ui.justDraggedNode) return;
  if (isNodeLocked(type)) {
    showToast(`'${type}' is locked: it is not implemented yet.`, 'error');
    return;
  }
  closeHelp();
  ui.selectedNodeId = type;
  popup.nodeType = type;
  popup.snapshot = deepCopy(nodeStates[type]);
  inputPopupPriorBuffer = type === 'input' ? globalState.buffer : null;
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
  if (newMic !== null) {
    popup.tempState.dev = newMic;
    popup.snapshot.dev = newMic;
  }
  return true;
}

/** OK in the dialog. */
export function applyNodePopup(): void {
  closeHelp();
  const s = popup.tempState;
  // A toggle the backend refuses must not be saved, so wait for open replies (KD-048).
  whenTogglesSettled(s, () => {
    if (s && popup.tempState === s) commitNodePopup();
  });
}

/** Save what the dialog holds and close it. */
function commitNodePopup(): void {
  const type = popup.nodeType;
  const s = popup.tempState;
  if (!type || !s) return;
  cancelNodePreview();
  nodeStates[type] = deepCopy(s);
  globalState.activeOverarching = 'custom';
  void syncNodeParams(type, s, false);
  if (type === 'input' && typeof s.dev === 'string' && s.dev) {
    globalState.mic = s.dev;
    void syncGlobalSettings({ active_overarching: 'custom', mic: s.dev, input_device_index: micDeviceIndex(s.dev), silent: true });
  } else {
    void syncGlobalSettings({ active_overarching: 'custom', silent: true });
  }
  closeNodeModal();
}

/** Cancel: put the values from before back. */
export function cancelNodePopup(): void {
  closeHelp();
  const type = popup.nodeType;
  const snap = popup.snapshot;
  const s = popup.tempState;
  cancelNodePreview();
  if (type && snap) {
    const queue = s ? toggleQueues.get(s) : undefined;
    if (queue) queue.cancelled = true;
    void syncNodeParams(type, snap, true);
    if (type === 'input' && s && snap.dev && snap.dev !== s.dev) {
      globalState.mic = String(snap.dev);
      nodeStates.input.dev = snap.dev;
      const restoreBuf = inputPopupPriorBuffer ? parseInt(inputPopupPriorBuffer, 10) : undefined;
      if (restoreBuf) {
        globalState.buffer = String(restoreBuf);
        player.setEngineBufferSize(restoreBuf);
      }
      void syncGlobalSettings({
        mic: String(snap.dev),
        input_device_index: micDeviceIndex(String(snap.dev)),
        ...(restoreBuf ? { buffer: restoreBuf } : {}),
        silent: true,
      });
    }
  }
  inputPopupPriorBuffer = null;
  if (type) closeNodeModal();
}

/** Choose a microphone in the Mic Input dialog. */
export function handleInputMicChange(micName: string): void {
  if (popup.tempState) popup.tempState.dev = micName;
  globalState.mic = micName;
  nodeStates.input.dev = micName;
  void syncGlobalSettings({ mic: micName, input_device_index: micDeviceIndex(micName), silent: false });
  if (popup.tempState) void syncNodeParams('input', popup.tempState, true);
}

/** A value of the dialog changed: let the app preview it. */
export function onPopupBodyMutated(): void {
  if (bridge.online && popup.nodeType && popup.tempState) scheduleNodePreview(popup.nodeType, popup.tempState);
}
