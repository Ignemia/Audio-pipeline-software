// What the page does when the app has replaced the settings, for example by a profile or a file.
import { record, recordOrNull } from './apiValues';
import { refillSettings } from './settingsSession';
import { applyHydratedSettings } from './wsBridge';
import { refreshOutputRouting } from './wsOutputRouting';
import { closeReplacedNodePopup } from './wsPopup';

/** Show the settings of an answer that replaced them, everywhere on the page. */
export async function applyReplacedSettings(data: Record<string, unknown>): Promise<boolean> {
  closeReplacedNodePopup();
  applyHydratedSettings(record(data.settings), recordOrNull(data.settings_status));
  await refreshOutputRouting(); // the new settings may carry their own destination or monitor
  refillSettings(); // an open Settings page shows the new values from now on
  return true;
}
