// Controller of the Settings tab: mode cards, overarching preset, devices.
import { reactive } from 'vue';
import { PRESET_TEXT } from '../constants/eqPresetConstants';
import { MONITOR_DEFAULT_LABEL } from '../constants/monitorOutput';
import { MONITOR_NOT_SET_TOAST, TOAST_LONG_MS } from '../constants/toastConstants';
import { isOverarchingPresetId, OVERARCHING_PRESETS, type OverarchingPreset, type OverarchingValues } from '../constants/overarchingPresets';
import type { MonitorChoice } from '../types/outputRouting';
import type { ConfigMode, NodeId, NodeStateMap } from '../types/pipeline';
import { loadVoicePreset } from './eqPresetStore';
import { gameWarningEdit, keepEdits, type SettingsDraft } from './settingsDraft';
import { micDefaultLatencyMs, micDeviceIndex, micRecommendedBufferSize } from './micDevices';
import { showToast } from './toast';
import { applyMonitorOutput, refreshMonitorOutputs } from './wsMonitorOutput';
import { adoptInputDevice } from './micInputDialog';
import { adoptDetailLevel, closeReplacedNodePopup } from './wsPopup';
import { isServerMonitor, refreshOutputRouting, setMonitorRoute } from './wsOutputRouting';
import { type GlobalSyncPayload, saveGlobalSettingsAndSay, syncFullSettingsSnapshot, syncGlobalSettings } from './settingsSave';
import { adoptBufferSize } from './wsTransport';
import { adoptMicrophone, globalState, nodeStates, ui } from './wsState';

export const settingsDraft = reactive<SettingsDraft>({
  mode: 'basic',
  overarching: 'close_balanced',
  presetChanged: false,
  mic: '',
  monitorChoice: { target: 'browser', device: '' },
  buffer: '128',
  bufferAutoMatched: false,
  bufferAutoNote: '',
  gameWarning: null,
});

/** What the page was last filled with: a field that differs was changed by the user. */
let filledWith: SettingsDraft = { ...settingsDraft };

/** The values in use now. */
function currentSettings(): SettingsDraft {
  return {
    mode: globalState.appMode,
    overarching: globalState.activeOverarching,
    presetChanged: false,
    mic: globalState.mic,
    monitorChoice: monitorChoiceOf(isServerMonitor(), globalState.phones),
    buffer: globalState.buffer,
    bufferAutoMatched: false,
    bufferAutoNote: '',
    gameWarning: null,
  };
}

/** Fill the Settings page and read the device lists again. */
function showSettings(shown: SettingsDraft, fresh: SettingsDraft): void {
  ui.help = null;
  Object.assign(settingsDraft, shown);
  filledWith = fresh;
  void refreshMonitorOutputs();
  void refreshOutputRouting();
  ui.hasSettingsDraft = true;
}

/** Fill the page with the values in use; unsaved changes are dropped. */
export function openSettingsDraft(): void {
  const fresh = currentSettings();
  showSettings(fresh, fresh);
}

/** Back on a page with unsaved changes: they stay, everything else is read again. */
export function refreshSettingsDraft(): void {
  const fresh = currentSettings();
  showSettings(keepEdits({ ...settingsDraft }, filledWith, fresh), fresh);
}

/** The monitor choice for a saved device name; the browser's default output is saved under its label, which is no device. */
export function monitorChoiceOf(server: boolean, name: string): MonitorChoice {
  return { target: server ? 'hardware' : 'browser', device: name === MONITOR_DEFAULT_LABEL ? '' : name };
}

/** Send the monitor to the chosen place and device; false when the app refuses, then the old device stays. */
async function applyMonitorChoice({ target, device }: MonitorChoice): Promise<boolean> {
  const server = target === 'hardware';
  const name = device || (server ? '' : MONITOR_DEFAULT_LABEL);
  if ((server || isServerMonitor()) && !(await setMonitorRoute(target, name))) return false;
  globalState.phones = name;
  if (!server) await applyMonitorOutput(name);
  return true;
}

/** "Don't warn me again" is undone here; like the other settings it waits for OK. */
export function setGameWarning(enabled: boolean): void {
  settingsDraft.gameWarning = gameWarningEdit(enabled, globalState.gameWarning);
}

/** Sent only when the user changed it, so a choice made with the hotkey is not undone. */
function applyGameWarning(): void {
  if (settingsDraft.gameWarning === null) return;
  globalState.gameWarning = settingsDraft.gameWarning;
  void syncGlobalSettings({ game_warning: settingsDraft.gameWarning });
}

/** Choose the level of detail. */
export function selectGlobalMode(mode: ConfigMode): void {
  settingsDraft.mode = mode;
}

/** Choose a preset for the whole chain. */
export function onSelectGlobalOverarching(presetKey: string): void {
  if (!isOverarchingPresetId(presetKey)) return;
  settingsDraft.overarching = presetKey;
  settingsDraft.presetChanged = true;
}

/** Choose a microphone, with the block size that suits it. */
export function onSelectGlobalMic(micName: string): void {
  settingsDraft.mic = micName;
  const rec = micRecommendedBufferSize(micName);
  if (rec !== null) {
    settingsDraft.buffer = String(rec);
    const latMs = micDefaultLatencyMs(micName);
    settingsDraft.bufferAutoMatched = true;
    settingsDraft.bufferAutoNote =
      latMs !== null
        ? `Auto-matched to microphone (${latMs.toFixed(1)} ms native period) — adjust slider anytime`
        : 'Auto-matched to microphone — adjust slider anytime';
  } else {
    settingsDraft.bufferAutoMatched = false;
    settingsDraft.bufferAutoNote = '';
  }
}

/** Choose the block size by hand. */
export function setSettingsDraftBuffer(bufferSamples: string): void {
  settingsDraft.buffer = bufferSamples;
  settingsDraft.bufferAutoMatched = false;
  settingsDraft.bufferAutoNote = '';
}

/** Write the values of a whole-pipeline preset into the nodes; everything else in them stays. */
export function applyOverarchingValues(states: NodeStateMap, values: OverarchingValues): void {
  for (const [nodeId, nodeValues] of Object.entries(values)) Object.assign(states[nodeId as NodeId], nodeValues);
}

let globalApplySerial = 0;
let pendingFullSnapshot = false;

/** Take the level of detail for the page and for every node. */
function applyDetailLevel(mode: ConfigMode): void {
  if (mode !== globalState.appMode) adoptDetailLevel(mode);
  globalState.appMode = mode;
  for (const key of Object.keys(nodeStates) as NodeId[]) nodeStates[key].mode = mode;
}

/** Take the microphone and the block size; an open Mic Input dialog must not put the old ones back. */
function applyMicAndBuffer(mic: string, buffer: string): void {
  const isNewMic = mic !== globalState.mic;
  if (isNewMic || buffer !== globalState.buffer) adoptInputDevice(isNewMic ? mic : null);
  adoptMicrophone(mic);
  adoptBufferSize(parseInt(buffer, 10));
}

/** Put the values of a chosen all-filter preset into the nodes; null without a newly chosen one. */
function applyChosenPreset(): OverarchingPreset | null {
  const preset = settingsDraft.presetChanged ? OVERARCHING_PRESETS[settingsDraft.overarching] : null;
  if (!preset?.values) return null;
  closeReplacedNodePopup();
  globalState.activeOverarching = settingsDraft.overarching;
  applyOverarchingValues(nodeStates, preset.values);
  // The equalizer keeps its preset name until its new voice preset is in.
  for (const key of Object.keys(nodeStates) as NodeId[]) if (key !== 'eq') delete nodeStates[key]._activePreset;
  return preset;
}

/** OK: put the chosen values in use. */
export function applySettingsDraft(): void {
  const serial = ++globalApplySerial;
  applyMicAndBuffer(settingsDraft.mic, settingsDraft.buffer);
  applyDetailLevel(settingsDraft.mode);
  const preset = applyChosenPreset();
  pendingFullSnapshot = pendingFullSnapshot || preset !== null;
  applyGameWarning();
  const equalizer = preset?.eqPreset ? loadChainEqualizer(preset.eqPreset, serial) : Promise.resolve(true);
  void Promise.allSettled([applyMonitorChoice(settingsDraft.monitorChoice), equalizer]).then(([monitor]) => {
    if (serial !== globalApplySerial) return;
    const syncFull = pendingFullSnapshot;
    pendingFullSnapshot = false;
    void finishGlobalApply(syncFull, monitor.status === 'fulfilled' && monitor.value);
  });
  ui.hasSettingsDraft = false;
}

/** The equalizer curve of an all-filter preset; says so when it could not be loaded. */
async function loadChainEqualizer(presetId: string, serial: number): Promise<boolean> {
  const draft = { ...nodeStates.eq };
  const loaded = await loadVoicePreset(draft, presetId);
  if (serial !== globalApplySerial) return false;
  if (loaded) {
    Object.assign(nodeStates.eq, {
      bandCount: draft.bandCount,
      frequencies: draft.frequencies,
      gains: draft.gains,
      slopes: draft.slopes,
      slopeManual: draft.slopeManual,
      curveType: draft.curveType,
      _activePreset: draft._activePreset,
    });
  } else {
    showToast(PRESET_TEXT.chainLoadFailed, 'error');
  }
  return loaded;
}

/** The global values as the app saves them. */
function globalPayload(): GlobalSyncPayload {
  return {
    app_mode: globalState.appMode,
    active_overarching: globalState.activeOverarching,
    hardware_tier: globalState.hardwareTier,
    mic: globalState.mic,
    phones: globalState.phones,
    input_device_index: micDeviceIndex(globalState.mic),
    buffer: parseInt(globalState.buffer, 10),
  };
}

/** Save the values, everything after a preset; the success message must not hide a refused monitor. */
async function finishGlobalApply(shouldApplyPreset: boolean, isMonitorSet: boolean): Promise<boolean> {
  const isSaved = await (shouldApplyPreset ? syncFullSettingsSnapshot() : saveGlobalSettingsAndSay(globalPayload()));
  if (isSaved && !isMonitorSet) showToast(MONITOR_NOT_SET_TOAST, 'error', TOAST_LONG_MS);
  return isSaved && isMonitorSet;
}

/** Drop the changes. */
export function cancelSettingsDraft(): void {
  Object.assign(settingsDraft, filledWith);
  ui.hasSettingsDraft = false;
}
