// Port of the legacy global settings popup controller (mode cards, overarching preset, devices).
import { reactive } from 'vue';
import { PRESET_TEXT } from '../constants/eqPresetConstants';
import { OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import type { ConfigMode, NodeId } from '../types/pipeline';
import { loadVoicePreset } from './eqPresetStore';
import { micDefaultLatencyMs, micDeviceIndex, micRecommendedBufferSize, showToast } from './wsBridge';
import { applyMonitorOutput, refreshMonitorOutputs } from './wsMonitorOutput';
import { outputRouting, refreshOutputRouting, setMonitorRoute } from './wsOutputRouting';
import { syncFullSettingsSnapshot, syncGlobalSettings } from './wsSync';
import { player } from './wsTransport';
import { globalState, nodeStates, popup, ui } from './wsState';

export const globalTemp = reactive({
  mode: 'basic' as ConfigMode,
  overarching: 'close_balanced',
  presetChanged: false,
  mic: '',
  phones: '',
  monitorChoice: '', // 'browser|<label>' or 'server|<device name>' (Task 21-002A)
  buffer: '128',
  bufferAutoMatched: false,
  bufferAutoNote: '',
  snapshotMode: 'basic' as ConfigMode,
  snapshotOverarching: 'close_balanced',
});

export function openGlobalPopup(): void {
  ui.help = null;
  globalTemp.snapshotMode = globalState.appMode;
  globalTemp.snapshotOverarching = globalState.activeOverarching;
  globalTemp.mode = globalState.appMode;
  globalTemp.overarching = globalState.activeOverarching;
  globalTemp.presetChanged = false;
  globalTemp.mic = globalState.mic;
  globalTemp.phones = globalState.phones;
  globalTemp.monitorChoice = monitorChoiceOf(outputRouting.monitorTarget === 'hardware', globalState.phones);
  globalTemp.buffer = globalState.buffer;
  globalTemp.bufferAutoMatched = false;
  globalTemp.bufferAutoNote = '';
  void refreshMonitorOutputs();
  void refreshOutputRouting();
  ui.globalOpen = true;
}

export const MONITOR_BROWSER_PREFIX = 'browser|';
export const MONITOR_SERVER_PREFIX = 'server|';

export function monitorChoiceOf(server: boolean, name: string): string {
  return (server ? MONITOR_SERVER_PREFIX : MONITOR_BROWSER_PREFIX) + name;
}

async function applyMonitorChoice(choice: string): Promise<boolean> {
  const server = choice.startsWith(MONITOR_SERVER_PREFIX);
  const name = choice.slice((server ? MONITOR_SERVER_PREFIX : MONITOR_BROWSER_PREFIX).length);
  globalState.phones = name;
  const wasServer = outputRouting.monitorTarget === 'hardware';
  if (server || wasServer) await setMonitorRoute(server ? 'hardware' : 'browser', name);
  if (!server) await applyMonitorOutput(name);
  return true;
}

/** Saved at once, like the monitor device: "Don't warn me again" is undone here. */
export function setGameWarning(enabled: boolean): void {
  globalState.gameWarning = enabled;
  void syncGlobalSettings({ game_warning: enabled, silent: true });
}

export function selectGlobalMode(mode: ConfigMode): void {
  globalTemp.mode = mode;
}

export function onSelectGlobalOverarching(presetKey: string): void {
  globalTemp.overarching = presetKey;
  globalTemp.presetChanged = true;
}

export function onSelectGlobalMic(micName: string): void {
  globalTemp.mic = micName;
  const rec = micRecommendedBufferSize(micName);
  if (rec !== null) {
    globalTemp.buffer = String(rec);
    const latMs = micDefaultLatencyMs(micName);
    globalTemp.bufferAutoMatched = true;
    globalTemp.bufferAutoNote =
      latMs !== null
        ? `Auto-matched to microphone (${latMs.toFixed(1)} ms native period) — adjust slider anytime`
        : 'Auto-matched to microphone — adjust slider anytime';
  } else {
    globalTemp.bufferAutoMatched = false;
    globalTemp.bufferAutoNote = '';
  }
}

export function setGlobalTempBuffer(bufferSamples: string): void {
  globalTemp.buffer = bufferSamples;
  globalTemp.bufferAutoMatched = false;
  globalTemp.bufferAutoNote = '';
}

let globalApplySerial = 0;
let pendingFullSnapshot = false;

export function applyGlobalPopup(): void {
  const serial = ++globalApplySerial;
  globalState.appMode = globalTemp.mode;
  popup.configMode = globalTemp.mode;
  for (const key of Object.keys(nodeStates) as NodeId[]) nodeStates[key].mode = globalTemp.mode;

  const preset = OVERARCHING_PRESETS[globalTemp.overarching];
  const shouldApplyPreset = Boolean(
    globalTemp.presetChanged && globalTemp.overarching && globalTemp.overarching !== 'custom' && preset && typeof preset.apply === 'function'
  );
  if (shouldApplyPreset && preset.apply) {
    globalState.activeOverarching = globalTemp.overarching;
    preset.apply(nodeStates);
    // The equalizer keeps its preset name until its new voice preset is in.
    for (const key of Object.keys(nodeStates) as NodeId[]) if (key !== 'eq') delete nodeStates[key]._activePreset;
  }
  pendingFullSnapshot = pendingFullSnapshot || shouldApplyPreset;

  globalState.mic = globalTemp.mic;
  globalState.inputDeviceIndex = micDeviceIndex(globalTemp.mic);
  nodeStates.input.dev = globalState.mic;
  globalState.buffer = globalTemp.buffer;
  player.setEngineBufferSize(parseInt(globalState.buffer, 10));
  const choice = globalTemp.monitorChoice || monitorChoiceOf(false, globalTemp.phones);
  const equalizer = shouldApplyPreset && preset?.eqPreset
    ? loadChainEqualizer(preset.eqPreset, serial)
    : Promise.resolve(true);
  void Promise.allSettled([applyMonitorChoice(choice), equalizer]).then(() => {
    if (serial !== globalApplySerial) return;
    const syncFull = pendingFullSnapshot;
    pendingFullSnapshot = false;
    finishGlobalApply(syncFull);
  });
  ui.globalOpen = false;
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

function finishGlobalApply(shouldApplyPreset: boolean): void {
  if (shouldApplyPreset) {
    void syncFullSettingsSnapshot();
  } else {
    void syncGlobalSettings({
      app_mode: globalState.appMode,
      active_overarching: globalState.activeOverarching,
      hardware_tier: globalState.hardwareTier,
      mic: globalState.mic,
      phones: globalState.phones,
      input_device_index: micDeviceIndex(globalState.mic),
      buffer: parseInt(globalState.buffer, 10),
    });
  }
}

export function cancelGlobalPopup(): void {
  globalTemp.mode = globalTemp.snapshotMode;
  globalTemp.overarching = globalTemp.snapshotOverarching;
  ui.globalOpen = false;
}
