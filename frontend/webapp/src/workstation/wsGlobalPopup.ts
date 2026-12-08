// Port of the legacy global settings popup controller (mode cards, overarching preset, devices).
import { reactive } from 'vue';
import { OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import type { ConfigMode, NodeId } from '../types/pipeline';
import { micDeviceIndex } from './wsBridge';
import { applyMonitorOutput, refreshMonitorOutputs } from './wsMonitorOutput';
import { syncFullSettingsSnapshot, syncGlobalSettings } from './wsSync';
import { globalState, nodeStates, popup, ui } from './wsState';

export const globalTemp = reactive({
  mode: 'basic' as ConfigMode,
  overarching: 'close_balanced',
  presetChanged: false,
  mic: '',
  phones: '',
  buffer: '128',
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
  globalTemp.buffer = globalState.buffer;
  void refreshMonitorOutputs();
  ui.globalOpen = true;
}

export function selectGlobalMode(mode: ConfigMode): void {
  globalTemp.mode = mode;
}

export function onSelectGlobalOverarching(presetKey: string): void {
  globalTemp.overarching = presetKey;
  globalTemp.presetChanged = true;
}

export function applyGlobalPopup(): void {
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
    for (const key of Object.keys(nodeStates) as NodeId[]) delete nodeStates[key]._activePreset;
  }

  globalState.mic = globalTemp.mic;
  globalState.inputDeviceIndex = micDeviceIndex(globalTemp.mic);
  nodeStates.input.dev = globalState.mic;
  globalState.phones = globalTemp.phones;
  void applyMonitorOutput(globalState.phones);
  globalState.buffer = globalTemp.buffer;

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
  ui.globalOpen = false;
}

export function cancelGlobalPopup(): void {
  globalTemp.mode = globalTemp.snapshotMode;
  globalTemp.overarching = globalTemp.snapshotOverarching;
  ui.globalOpen = false;
}
