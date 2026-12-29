// Controller of the Settings tab: mode cards, overarching preset, devices.
import { reactive } from 'vue';
import { DEFAULT_BLOCK_SAMPLES } from '../constants/audioConstants';
import { PRESET_TEXT } from '../constants/eqPresetConstants';
import { DEFAULT_MIC_SYSTEM } from '../constants/micConstants';
import { MONITOR_NOT_SET_TOAST, TOAST_LONG_MS } from '../constants/toastConstants';
import { isOverarchingPresetId, OVERARCHING_PRESETS, type OverarchingPreset, type OverarchingValues } from '../constants/overarchingPresets';
import type { MonitorChoice } from '../types/outputRouting';
import type { ConfigMode, NodeId, NodeStateMap } from '../types/pipeline';
import { connection } from './connection';
import { loadVoicePreset } from './eqPresetStore';
import { gameWarningEdit, keepEdits, type SettingsDraft } from './settingsDraft';
import { micDeviceIndex, micRecommendedBufferSize } from './micDevices';
import { micOfListValue } from './micOptions';
import { showToast } from './toast';
import { applyMonitorOutput, refreshMonitorOutputs } from './wsMonitorOutput';
import { adoptInputDevice } from './micInputDialog';
import { adoptDetailLevel, closeReplacedNodePopup } from './wsPopup';
import { isServerMonitor, refreshOutputRouting, setMonitorRoute } from './wsOutputRouting';
import { type GlobalSyncPayload, pageValuesOf, saySettingsSaved, sendFullSettings, sendGlobalSettings, syncGlobalSettings } from './settingsSave';
import { settingsLine } from './requestLine';
import type { PageValues } from './pageValues';
import { type SaveAnswer, saveChange } from './savedChange';
import { deepCopy, globalState, nodeStates, ui } from './wsState';

export const settingsDraft = reactive<SettingsDraft>({
  mode: 'basic',
  overarching: 'close_balanced',
  presetChanged: false,
  mic: '',
  micSystem: DEFAULT_MIC_SYSTEM,
  monitorChoice: { target: 'browser', device: '' },
  buffer: String(DEFAULT_BLOCK_SAMPLES),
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
    micSystem: globalState.micSystem,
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

/** The monitor choice for a saved device name; an empty one is the default output. */
export function monitorChoiceOf(server: boolean, name: string): MonitorChoice {
  return { target: server ? 'hardware' : 'browser', device: name };
}

/** "Don't warn me again" is undone here; like the other settings it waits for OK. */
export function setGameWarning(enabled: boolean): void {
  settingsDraft.gameWarning = gameWarningEdit(enabled, globalState.gameWarning);
}

/** Sent only when the user changed it, so a choice made with the hotkey is not undone. */
function applyGameWarning(): void {
  if (settingsDraft.gameWarning === null) return;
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
export function onSelectGlobalMic(value: string): void {
  const { name, system } = micOfListValue(value);
  settingsDraft.mic = name;
  settingsDraft.micSystem = system;
  const rec = micRecommendedBufferSize(name, system);
  if (rec !== null) {
    settingsDraft.buffer = String(rec);
    settingsDraft.bufferAutoMatched = true;
    settingsDraft.bufferAutoNote = 'Auto-matched to microphone — adjust slider anytime';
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

/** Let an open node dialog take the values of the page; the result undoes that when the app refuses them. */
function adoptIntoDialog({ mode, mic, micSystem, buffer }: SettingsDraft): () => void {
  const isNewMic = mic !== globalState.mic || micSystem !== globalState.micSystem;
  const undoLevel = mode === globalState.appMode ? () => {} : adoptDetailLevel(mode);
  const undoMic = isNewMic || buffer !== globalState.buffer ? adoptInputDevice(isNewMic ? mic : null, micSystem) : () => {};
  return () => {
    undoLevel();
    undoMic();
  };
}

/** All nodes with a newly chosen level of detail and the values of a newly chosen preset; none without either. */
function chosenNodes(newMode: ConfigMode | undefined, preset: OverarchingPreset | null): Partial<NodeStateMap> {
  if (!newMode && !preset) return {};
  const nodes = deepCopy(nodeStates);
  if (preset?.values) applyOverarchingValues(nodes, preset.values);
  for (const key of Object.keys(nodes) as NodeId[]) {
    if (newMode) nodes[key].mode = newMode;
    // The equalizer keeps its preset name until its new voice preset is in.
    if (preset && key !== 'eq') delete nodes[key]._activePreset;
  }
  return nodes;
}

/** OK: show the chosen values and save them after the changes before them; refused ones go back. */
export function applySettingsDraft(): void {
  const draft = { ...settingsDraft };
  const chosen: OverarchingPreset | null = draft.presetChanged ? OVERARCHING_PRESETS[draft.overarching] : null;
  const preset = chosen?.values ? chosen : null;
  if (preset) closeReplacedNodePopup();
  const undoDialog = adoptIntoDialog(draft);
  applyGameWarning();
  // The app gives a level it is sent to every node, so one the user left alone is not sent.
  const newMode = draft.mode === globalState.appMode ? undefined : draft.mode;
  const globals: GlobalSyncPayload = {
    ...(newMode ? { app_mode: newMode } : {}),
    active_overarching: preset ? draft.overarching : globalState.activeOverarching,
    mic: draft.mic,
    input_device_index: micDeviceIndex(draft.mic, draft.micSystem),
    buffer: parseInt(draft.buffer, 10),
  };
  const values = { ...pageValuesOf(globals), ...chosenNodes(newMode, preset) };
  /** After other settings came in: a preset sends what the page shows by then, all else only what was chosen. */
  const takenAnew = (): Partial<PageValues> => (preset ? {} : { ...pageValuesOf(globals), ...chosenNodes(newMode, null) });
  const save = (): Promise<SaveAnswer> => settingsLine(() => sendSettings(globals, preset, draft.monitorChoice));
  void saveChange(values, save, takenAnew).then((isTaken) => {
    if (isTaken || !connection.online) return;
    undoDialog();
    if (ui.hasSettingsDraft) refreshSettingsDraft(); // the page was opened again with the refused values
  });
  ui.hasSettingsDraft = false;
}

/** Send the monitor to the chosen place; false when the app refuses, then the old device stays. */
async function setMonitorPlace({ target, device }: MonitorChoice): Promise<boolean> {
  return target === 'hardware' || isServerMonitor() ? setMonitorRoute(target, device) : true;
}

/** Say that everything is saved except the monitor; the success message must not hide that. */
function tellMonitorNotSet(): void {
  showToast(MONITOR_NOT_SET_TOAST, 'error', TOAST_LONG_MS);
}

/** Send what OK asks for: the monitor's place first, then everything after a preset, else the global values. */
async function sendSettings(globals: GlobalSyncPayload, preset: OverarchingPreset | null, monitor: MonitorChoice): Promise<SaveAnswer> {
  const equalizer = preset?.eqPreset ? loadChainEqualizer(preset.eqPreset) : null;
  const [isMonitorSet] = await Promise.all([setMonitorPlace(monitor), equalizer]);
  const confirm = isMonitorSet ? undefined : tellMonitorNotSet;
  /** Save the values with the monitor device the page shows by then. */
  const send = (): Promise<SaveAnswer> =>
    preset ? sendFullSettings(confirm) : sendGlobalSettings({ ...globals, phones: globalState.phones }, confirm ?? saySettingsSaved);
  if (!isMonitorSet) return send();
  if (monitor.target === 'hardware') globalState.phones = monitor.device; // the app has saved it with the place
  let answer: SaveAnswer = false;
  await saveChange({ phones: monitor.device }, async () => {
    await applyMonitorOutput(monitor.device).catch(() => false); // a page without sound still saves
    answer = await send();
    return answer;
  });
  if (globalState.phones !== monitor.device) void applyMonitorOutput(globalState.phones);
  return answer;
}

/** The equalizer curve of an all-filter preset; says so when it could not be loaded. */
async function loadChainEqualizer(presetId: string): Promise<boolean> {
  const draft = { ...nodeStates.eq };
  const loaded = await loadVoicePreset(draft, presetId);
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

/** Drop the changes. */
export function cancelSettingsDraft(): void {
  Object.assign(settingsDraft, filledWith);
  ui.hasSettingsDraft = false;
}
