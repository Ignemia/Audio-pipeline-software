// OK of the Settings page: saves what was chosen there.
import { MONITOR_NOT_SET_TOAST, TOAST_LONG_MS } from '../constants/toastConstants';
import type { MonitorChoice } from '../types/outputRouting';
import type { ConfigMode, NodeId, NodeStateMap } from '../types/pipeline';
import { connection } from './connection';
import { micDeviceIndex } from './micDevices';
import { adoptInputDevice } from './micInputDialog';
import type { PageValues } from './pageValues';
import { PROFILE_SKIPPED } from './profileList';
import { chooseProfile } from './profilesStore';
import { settingsLine } from './requestLine';
import { type SaveAnswer, saveChange } from './savedChange';
import type { SettingsDraft } from './settingsDraft';
import { refreshSettingsDraft, settingsDraft } from './settingsEdit';
import { type GlobalSyncPayload, pageValuesOf, saySettingsSaved, sendGlobalSettings, syncGlobalSettings } from './settingsSave';
import { showToast } from './toast';
import { openAppTab } from './useAppTab';
import { applyMonitorOutput } from './wsMonitorOutput';
import { isServerMonitor, setMonitorRoute } from './wsOutputRouting';
import { adoptDetailLevel } from './wsPopup';
import { deepCopy, globalState, nodeStates, ui } from './wsState';

/** Sent only when the user changed it, so a choice made with the hotkey is not undone. */
function applyGameWarning(): void {
  if (settingsDraft.gameWarning === null) return;
  void syncGlobalSettings({ game_warning: settingsDraft.gameWarning });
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

/** All nodes with a newly chosen level of detail; none without one. */
function nodesAtLevel(newMode: ConfigMode | undefined): Partial<NodeStateMap> {
  if (!newMode) return {};
  const nodes = deepCopy(nodeStates);
  for (const key of Object.keys(nodes) as NodeId[]) nodes[key].mode = newMode;
  return nodes;
}

/**
 * OK: show the chosen values and save them after the changes before them; refused ones go back. A chosen
 * setup comes after them, because its filters work in Basic whatever the level of detail is.
 */
function applySettingsDraft(): void {
  const draft = { ...settingsDraft };
  const undoDialog = adoptIntoDialog(draft);
  applyGameWarning();
  // The app gives a level it is sent to every node, so one the user left alone is not sent.
  const newMode = draft.mode === globalState.appMode ? undefined : draft.mode;
  const globals: GlobalSyncPayload = {
    ...(newMode ? { app_mode: newMode } : {}),
    mic: draft.mic,
    input_device_index: micDeviceIndex(draft.mic, draft.micSystem),
    buffer: parseInt(draft.buffer, 10),
  };
  /** Read again when other settings came in meanwhile: only what was chosen changes in them. */
  const chosen = (): Partial<PageValues> => ({ ...pageValuesOf(globals), ...nodesAtLevel(newMode) });
  const setup = draft.profile === PROFILE_SKIPPED ? null : draft.profile;
  let isAllSaved = false;
  /** The values are saved; a setup that follows says so for both. */
  const confirm = (): void => {
    isAllSaved = true;
    if (setup === null) saySettingsSaved();
  };
  /** Send the chosen values once the changes before them are saved. */
  const save = (): Promise<SaveAnswer> => settingsLine(() => sendSettings(globals, draft.monitorChoice, confirm));
  void saveChange(chosen(), save, chosen).then((isTaken) => {
    if (isTaken || !connection.online) return;
    undoDialog();
    if (ui.hasSettingsDraft) refreshSettingsDraft(); // the page was opened again with the refused values
  });
  if (draft.profile !== null) void chooseProfile(draft.profile, draft.earbuds, () => !isAllSaved);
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

/** Send what OK asks for: the monitor's place first, then the global values. */
async function sendSettings(globals: GlobalSyncPayload, monitor: MonitorChoice, confirm: () => void): Promise<SaveAnswer> {
  const isMonitorSet = await setMonitorPlace(monitor);
  /** Save the values with the monitor device the page shows by then. */
  const send = (): Promise<SaveAnswer> =>
    sendGlobalSettings({ ...globals, phones: globalState.phones }, isMonitorSet ? confirm : tellMonitorNotSet);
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

/** Apply the changes and go back to the graph. */
export function saveSettings(): void {
  applySettingsDraft();
  openAppTab('graph');
}
