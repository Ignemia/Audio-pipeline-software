// Changes on the settings page wait for OK. Looking at another view keeps them.
import { openProfiles } from './profilesStore';
import { openAppTab } from './useAppTab';
import { applySettingsDraft, cancelSettingsDraft, openSettingsDraft, refreshSettingsDraft } from './settingsEdit';
import { ui } from './wsState';

/** Start editing. Unsaved changes wait; everything else shows the value in use now. */
export function enterSettings(): void {
  if (ui.hasSettingsDraft) refreshSettingsDraft();
  else openSettingsDraft();
}

/** Apply the changes and go back to the graph. */
export function saveSettings(): void {
  applySettingsDraft();
  openAppTab('graph');
}

/** Drop the changes and go back to the graph. */
export function discardSettings(): void {
  cancelSettingsDraft();
  openAppTab('graph');
}

/**
 * The server's settings were replaced: an open Settings page must show the new values, or OK would
 * put the old ones back. Unsaved changes are dropped unless keepsEdits is set.
 */
export function refillSettings(keepsEdits = false): boolean {
  if (!ui.hasSettingsDraft) return false;
  if (keepsEdits) refreshSettingsDraft();
  else openSettingsDraft();
  return true;
}

/** Leave the settings and ask what the app is used for. Unsaved changes wait until a profile is applied. */
export function askForUsage(): void {
  openAppTab('graph');
  void openProfiles();
}
