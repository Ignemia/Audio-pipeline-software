// Whether the app is there. Only this module changes it.
import { reactive } from 'vue';

export const connection = reactive({
  online: false, // the page is connected; it stays so while the app is away for a while
  isHydrating: false, // the page takes over what the app holds: nothing is sent back meanwhile
  isConnecting: true, // the page just opened: the app neither answered nor failed to
  isOffline: true, // until the first answer or packet of the app, and again while it does not answer
});

/** The page connected to the app, or could not. */
export function setOnline(isOnline: boolean): void {
  connection.online = isOnline;
}

/** The page starts or ends taking over what the app holds. */
export function setHydrating(isHydrating: boolean): void {
  connection.isHydrating = isHydrating;
}

/** The app answers, or stopped answering. */
export function setOffline(isOffline: boolean): void {
  connection.isConnecting = false;
  connection.isOffline = isOffline;
}
