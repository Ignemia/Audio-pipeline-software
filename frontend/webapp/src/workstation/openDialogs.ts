// Whether something lies over the page and takes the keys.
import { profileStore } from './profilesApi';
import { ui } from './wsState';

/** True while the profiles dialog, the import report or a help popover is open. */
export function isDialogOpen(): boolean {
  return profileStore.open || ui.importReportOpen || Boolean(ui.help);
}
