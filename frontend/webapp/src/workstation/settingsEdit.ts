// Controller of the Settings tab: mode cards, ready-made setup, devices. settingsApply.ts saves them.
import { reactive } from 'vue';
import { DEFAULT_BLOCK_SAMPLES } from '../constants/audioConstants';
import { DEFAULT_MIC_SYSTEM } from '../constants/micConstants';
import type { MonitorChoice } from '../types/outputRouting';
import type { ConfigMode } from '../types/pipeline';
import { gameWarningEdit, keepEdits, type SettingsDraft } from './settingsDraft';
import { micRecommendedBufferSize } from './micDevices';
import { micOfListValue } from './micOptions';
import { isCustom, loadProfiles, PROFILE_SKIPPED, profileStore } from './profileList';
import { refreshMonitorOutputs } from './wsMonitorOutput';
import { isServerMonitor, refreshOutputRouting } from './wsOutputRouting';
import { globalState, ui } from './wsState';

export const settingsDraft = reactive<SettingsDraft>({
  mode: 'basic',
  profile: null,
  earbuds: false,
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
    profile: null,
    earbuds: false,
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
  void loadProfiles();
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

/** Choose the level of detail. */
export function selectGlobalMode(mode: ConfigMode): void {
  settingsDraft.mode = mode;
}

/** The setup to show: the user's own choice, else the one in use; the last entry stands for all other answers. */
export function shownProfile(edit: string | null = settingsDraft.profile): string {
  const id = edit ?? profileStore.current;
  return isCustom(id) ? PROFILE_SKIPPED : id;
}

/** Choose a setup for the whole chain; the one in use is no change. */
export function onSelectProfile(id: string): void {
  settingsDraft.profile = id === shownProfile(null) ? null : id;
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

/** Drop the changes. */
export function cancelSettingsDraft(): void {
  Object.assign(settingsDraft, filledWith);
  ui.hasSettingsDraft = false;
}
