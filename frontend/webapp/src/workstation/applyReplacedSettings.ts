// What the page does when the app has replaced the settings, for example by a profile or a file.
import { numOrNull, record } from './apiValues';
import { settingsLine } from './requestLine';
import { isSaved } from './savedNotLive';
import { readStoragePath } from './serverState';
import { readSettingsDocument } from './settingsDocument';
import { applyHydratedSettings } from './settingsHydration';
import { refillSettings } from './settingsSession';
import { enterPopupAudition, ownSelection, returnToSelection } from './wsAudition';
import { applyMonitorOutput } from './wsMonitorOutput';
import { type ApiResult, dataOf } from './wsHttp';
import { refreshOutputRouting } from './wsOutputRouting';
import { closeReplacedNodePopup } from './wsPopup';
import { globalState, popup } from './wsState';
import { adoptBufferSize } from './wsTransport';

/**
 * Show the settings of an answer that replaced them, everywhere on the page. `keepsSelection` is for
 * settings that say nothing about what is heard, like an imported file.
 */
export async function applyReplacedSettings(data: Record<string, unknown>, keepsSelection = false): Promise<boolean> {
  const selection = ownSelection();
  const wasDialogOpen = closeReplacedNodePopup(true); // it would send its old selection over the new settings
  applyHydratedSettings(readSettingsDocument(data.settings), { storagePath: readStoragePath(data.settings_status) });
  // After an import the app still plays the node of the closed dialog.
  if (wasDialogOpen && keepsSelection) returnToSelection(selection);
  const bufferSize = numOrNull(record(data.hydration).buffer_size);
  if (bufferSize !== null) adoptBufferSize(bufferSize); // the block size the engine really runs with
  await refreshOutputRouting(); // the new settings may carry their own destination or monitor
  void applyMonitorOutput(globalState.phones); // only now is it known who plays the monitor
  refillSettings(); // an open Settings page shows the new values from now on
  return true;
}

/**
 * Ask the app for other settings and show them before a change that waits meanwhile is sent, so that a
 * changed wire meets the new wiring.
 */
export async function replaceSettings(
  ask: () => Promise<ApiResult>,
  show: (data: Record<string, unknown>) => Promise<unknown>,
  isReplaced: (res: ApiResult) => boolean = isSaved,
): Promise<ApiResult> {
  return settingsLine(async () => {
    const res = await ask();
    const data = dataOf(res);
    if (data && isReplaced(res)) await show(data);
    else if (popup.nodeType) enterPopupAudition(popup.nodeType); // the app may have gone back to the saved choice
    return res;
  });
}
