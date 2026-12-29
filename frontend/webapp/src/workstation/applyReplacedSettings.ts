// What the page does when the app has replaced the settings, for example by a profile or a file.
import { numOrNull, record } from './apiValues';
import { readStoragePath } from './serverState';
import { readSettingsDocument } from './settingsDocument';
import { applyHydratedSettings } from './settingsHydration';
import { refillSettings } from './settingsSession';
import { applyMonitorOutput } from './wsMonitorOutput';
import { refreshOutputRouting } from './wsOutputRouting';
import { closeReplacedNodePopup } from './wsPopup';
import { globalState } from './wsState';
import { adoptBufferSize } from './wsTransport';

/** Show the settings of an answer that replaced them, everywhere on the page. */
export async function applyReplacedSettings(data: Record<string, unknown>): Promise<boolean> {
  closeReplacedNodePopup();
  applyHydratedSettings(readSettingsDocument(data.settings), { storagePath: readStoragePath(data.settings_status) });
  const bufferSize = numOrNull(record(data.hydration).buffer_size);
  if (bufferSize !== null) adoptBufferSize(bufferSize); // the block size the engine really runs with
  await refreshOutputRouting(); // the new settings may carry their own destination or monitor
  void applyMonitorOutput(globalState.phones); // only now is it known who plays the monitor
  refillSettings(); // an open Settings page shows the new values from now on
  return true;
}
