// Changes on the settings page wait for OK. Looking at another view keeps them.
import { openProfiles } from './profilesApi';
import { openAppTab } from './useAppTab';
import { applyGlobalPopup, cancelGlobalPopup, openGlobalPopup, refreshGlobalPopup } from './wsGlobalPopup';
import { ui } from './wsState';

/** Start editing. Unsaved changes wait; everything else shows the value in use now. */
export function enterSettings(): void {
  if (ui.globalOpen) refreshGlobalPopup();
  else openGlobalPopup();
}

export function saveSettings(): void {
  applyGlobalPopup();
  openAppTab('graph');
}

export function discardSettings(): void {
  cancelGlobalPopup();
  openAppTab('graph');
}

/**
 * The server's settings were replaced: an open Settings page must show the new values, or OK would
 * put the old ones back. Unsaved changes are dropped unless keepsEdits is set.
 */
export function refillSettings(keepsEdits = false): boolean {
  if (!ui.globalOpen) return false;
  if (keepsEdits) refreshGlobalPopup();
  else openGlobalPopup();
  return true;
}

/** Leave the settings and ask what the app is used for. Unsaved changes wait until a profile is applied. */
export function askForUsage(): void {
  openAppTab('graph');
  void openProfiles();
}
