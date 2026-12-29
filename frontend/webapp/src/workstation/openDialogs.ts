// Whether something lies over the page and takes the keys.
import { profileStore } from './profileList';
import { ui } from './wsState';

/** True while the profiles dialog, the import report, the list of delays, the health dialog or a help popover is open. */
export function isDialogOpen(): boolean {
  return profileStore.open || ui.importReportOpen || ui.delayListOpen || ui.healthOpen || Boolean(ui.help);
}
