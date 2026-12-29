// Whether something lies over the page and takes the keys.
import { profileStore } from './profilesStore';
import { ui } from './wsState';

/** True while the profiles dialog, the import report, the list of delays or a help popover is open. */
export function isDialogOpen(): boolean {
  return profileStore.open || ui.importReportOpen || ui.delayListOpen || Boolean(ui.help);
}
