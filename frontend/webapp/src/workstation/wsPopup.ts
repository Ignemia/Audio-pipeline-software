// Port of the legacy node popup controller: open/apply/cancel with snapshot, Basic/Advanced
// mode, presets, bypass, toggle chips, AEC/compressor/limiter macro handlers, help popover.
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { NODE_PRESETS } from '../constants/nodePresets';
import { CompressorMacroUiMapper, CompressorUiConstants as CU, LimiterUiConstants as LU } from '../constants/dspUiConstants';
import type { ConfigMode, NodeBaseState, NodeId } from '../types/pipeline';
import { enterPopupAudition, restoreGeneralMonitor, toggleGeneralMonitorNode } from './wsAudition';
import { micDeviceIndex, showToast } from './wsBridge';
import { generateLogFrequencies, resampleGains } from './eqMath';
import { cancelNodePreview, scheduleNodePreview, syncGlobalSettings, syncLoopbackDevice, syncNodeParams } from './wsSync';
import { bridge, deepCopy, globalState, isNodeLocked, nodeStates, popup, ui } from './wsState';
import { burstPlayer, player } from './wsTransport';

let inputPopupPriorBuffer: string | null = null;

export function closeHelp(): void {
  ui.help = null;
}

export function showHelp(ev: MouseEvent, key: string): void {
  ev.stopPropagation();
  closeHelp();
  const target = ev.currentTarget as HTMLElement | null;
  if (!target) return;
  const rect = target.getBoundingClientRect();
  const pWidth = 290;
  let top = rect.bottom + 8;
  let left = rect.left - 20;
  if (left + pWidth > window.innerWidth - 16) left = window.innerWidth - pWidth - 16;
  if (top + 220 > window.innerHeight) top = Math.max(10, rect.top - 220);
  ui.help = { key, top, left: Math.max(12, left) };
}

function rerender(): void {
  popup.renderKey += 1;
}

export function setNodeConfigMode(mode: ConfigMode): void {
  closeHelp();
  popup.configMode = mode;
  if (popup.tempState) popup.tempState.mode = mode;
  if (popup.nodeType && popup.tempState) {
    rerender();
    scheduleNodePreview(popup.nodeType, popup.tempState);
  }
}

export function applyAecBasicMacros(s: NodeBaseState): boolean {
  const pct = Math.max(0, Math.min(100, Number(s.aecStrength ?? 75)));
  s.aecStrength = pct;
  if (pct <= 0) {
    s.stepSize = 0.1;
    s.resDepthDb = 0;
    s.dtdSensitivity = 0.45;
  } else {
    const frac = pct / 100.0;
    s.stepSize = Math.round((0.1 + 0.45 * frac) * 10000) / 10000;
    s.resDepthDb = Math.round(22.0 * frac * 100) / 100;
    s.dtdSensitivity = Math.round((0.45 + 0.3 * frac) * 10000) / 10000;
  }
  return true;
}

export function handleAecStrengthInput(rawVal: string): void {
  const s = popup.tempState;
  if (!s) return;
  s.aecStrength = Math.max(0, Math.min(100, parseFloat(rawVal) || 0));
  if (popup.configMode !== 'adv') applyAecBasicMacros(s);
}

// Every PUT sends the whole popup state, so a value the backend rejected must not stay in it:
// it would make every later edit and Apply fail too.
function revertRejectedToggle(s: NodeBaseState, key: string, value: unknown, previous: unknown, ok: boolean): boolean {
  if (ok || !bridge.online || popup.tempState !== s || s[key] !== value) return false;
  if (previous === undefined) delete s[key];
  else s[key] = previous;
  rerender();
  return true;
}

export function applyPopupToggle(key: string, value: unknown, nextMode: ConfigMode | null = null): boolean {
  const s = popup.tempState;
  if (!s) return false;
  const previous = s[key];
  s[key] = value;
  setNodeConfigMode(nextMode || popup.configMode);
  if (popup.nodeType) {
    cancelNodePreview();
    void syncNodeParams(popup.nodeType, s, true).then((ok) => revertRejectedToggle(s, key, value, previous, ok));
    if (popup.nodeType === 'aec' && key === 'cancelSpeakerLoop') {
      const effectiveOn = Boolean(value) && !(popup.configMode !== 'adv' && Number(s.aecStrength ?? 75) <= 0);
      void syncLoopbackDevice(String(s.refDevice || 'default'), effectiveOn);
    }
  }
  return true;
}

export function applyNodePreset(presetKey: string): void {
  const type = popup.nodeType;
  const s = popup.tempState;
  if (!type || !s || !NODE_PRESETS[type]) return;
  const p = NODE_PRESETS[type][presetKey];
  if (!p) return;
  s._activePreset = presetKey;
  const presetGains = p.values.gains as number[] | undefined;
  if (type === 'eq' && presetGains) {
    const curCount = Number(s.bandCount || 10);
    const ref = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
    if (curCount === 10) {
      s.gains = deepCopy(presetGains);
      s.frequencies = ref;
    } else {
      const curFreqs = (s.frequencies as number[]) || generateLogFrequencies(curCount);
      s.gains = resampleGains(ref, presetGains, curFreqs);
    }
  } else {
    Object.assign(s, deepCopy(p.values));
  }
  rerender();
  scheduleNodePreview(type, s);
}

export function clearPresetSelection(): void {
  if (popup.tempState) popup.tempState._activePreset = null;
}

export function deriveCompSimpleFromDsp(s: NodeBaseState): void {
  if (s.whisperBoost === undefined) s.whisperBoost = CU.DEFAULT_WHISPER_BOOST_DB;
  if (s.yellTame === undefined) s.yellTame = CompressorMacroUiMapper.yellTameFromRatio(Number(s.ratio ?? CU.DEFAULT_RATIO));
  if (s.targetVol === undefined) s.targetVol = CU.DEFAULT_TARGET_VOL_DB;
}

function applyCompSimpleMacros(s: NodeBaseState): void {
  const resolved = CompressorMacroUiMapper.resolveBasic(
    Number(s.whisperBoost ?? CU.DEFAULT_WHISPER_BOOST_DB),
    Number(s.yellTame ?? CU.DEFAULT_YELL_TAME_PCT),
    Number(s.targetVol ?? CU.DEFAULT_TARGET_VOL_DB),
    Number(s.knee ?? CU.DEFAULT_KNEE_DB),
    Number(s.release ?? CU.DEFAULT_RELEASE_MS)
  );
  s.thresh = resolved.thresh;
  s.ratio = resolved.ratio;
  s.attack = resolved.attack;
  s.makeup = resolved.makeup;
}

export function handleCompMacro(key: 'whisperBoost' | 'yellTame' | 'targetVol', val: string | number): void {
  const s = popup.tempState;
  if (!s) return;
  s[key] = parseFloat(String(val));
  applyCompSimpleMacros(s);
  clearPresetSelection();
}

export function handleLimiterCeiling(val: string | number): boolean {
  const s = popup.tempState;
  if (!s) return false;
  s.ceiling = parseFloat(String(val));
  clearPresetSelection();
  return true;
}

export function setLimiterReaction(mode: string): boolean {
  const s = popup.tempState;
  if (!s) return false;
  const nextMode = mode === LU.REACTION_SMOOTH ? LU.REACTION_SMOOTH : LU.REACTION_FAST;
  const timing = LU.reactionTiming(nextMode);
  s.release = timing.release;
  s.lookahead = timing.lookahead;
  s.holdMs = timing.holdMs;
  return applyPopupToggle('reactionMode', nextMode, popup.configMode);
}

export function handleDenoiseModelChange(newModel: string): void {
  const s = popup.tempState;
  if (!s) return;
  s.model = newModel;
  delete s._activePreset;
  rerender();
}

export function openNodePopup(type: NodeId, shiftKey = false): void {
  if (ui.justDraggedNode) return;
  if (isNodeLocked(type)) {
    showToast(`'${type}' is locked in Implemented-Only Test Env until implemented.`, 'error');
    return;
  }
  if (shiftKey) {
    toggleGeneralMonitorNode(type);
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
  rerender();
}

export function togglePopupBypass(): void {
  if (!popup.tempState) return;
  popup.tempState.bypassed = !popup.tempState.bypassed;
  scheduleNodePreview(popup.nodeType, popup.tempState);
}

export function popupTitle(): string {
  return popup.nodeType ? `${NODE_CATALOG_META[popup.nodeType].title} Settings` : 'Node Settings';
}

function closeNodeModal(): void {
  if (burstPlayer.isPlaying()) void burstPlayer.stop();
  ui.selectedNodeId = null;
  popup.nodeType = null;
  popup.tempState = null;
  popup.snapshot = null;
  restoreGeneralMonitor();
}

export function applyNodePopup(): void {
  closeHelp();
  const type = popup.nodeType;
  const s = popup.tempState;
  if (!type || !s) return;
  cancelNodePreview();
  nodeStates[type] = deepCopy(s);
  globalState.activeOverarching = 'custom';
  void syncNodeParams(type, s, false);
  if (type === 'input' && typeof s.dev === 'string' && s.dev) {
    globalState.mic = s.dev;
    globalState.inputDeviceIndex = micDeviceIndex(s.dev);
    void syncGlobalSettings({ active_overarching: 'custom', mic: s.dev, input_device_index: micDeviceIndex(s.dev), silent: true });
  } else {
    void syncGlobalSettings({ active_overarching: 'custom', silent: true });
  }
  closeNodeModal();
}

export function cancelNodePopup(): void {
  closeHelp();
  const type = popup.nodeType;
  const snap = popup.snapshot;
  const s = popup.tempState;
  cancelNodePreview();
  if (type && snap) {
    void syncNodeParams(type, snap, true);
    if (type === 'input' && s && snap.dev && snap.dev !== s.dev) {
      globalState.mic = String(snap.dev);
      globalState.inputDeviceIndex = micDeviceIndex(globalState.mic);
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

export function handleInputMicChange(micName: string): void {
  if (popup.tempState) popup.tempState.dev = micName;
  globalState.mic = micName;
  globalState.inputDeviceIndex = micDeviceIndex(micName);
  nodeStates.input.dev = micName;
  void syncGlobalSettings({ mic: micName, input_device_index: micDeviceIndex(micName), silent: false });
  if (popup.tempState) void syncNodeParams('input', popup.tempState, true);
}

export function onPopupBodyMutated(): void {
  if (bridge.online && popup.nodeType && popup.tempState) scheduleNodePreview(popup.nodeType, popup.tempState);
}
