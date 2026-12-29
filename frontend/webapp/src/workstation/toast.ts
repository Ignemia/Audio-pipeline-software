// The short messages at the edge of the window.
import { TOAST_DEFAULT_MS } from '../constants/toastConstants';
import { ui, type ToastLink, type ToastVariant } from './wsState';

let hideTimerId: number | null = null;
let isWarning = false; // what is shown, or was shown last, is a warning
let showWaiting: (() => boolean) | null = null; // the newest message that came while a warning was shown

/** Take the message away; the one that waited for it comes next. */
function hideToast(): void {
  if (hideTimerId) window.clearTimeout(hideTimerId);
  ui.toast.visible = false;
  isWarning = false;
  showWaiting?.();
}

/** Show a message in place of the one that is there. */
function replaceToast(message: string, variant: ToastVariant, durationMs: number, link: ToastLink | null): boolean {
  isWarning = false;
  showWaiting = null;
  ui.toast.message = String(message);
  ui.toast.variant = variant;
  ui.toast.link = link;
  ui.toast.visible = true;
  if (hideTimerId) window.clearTimeout(hideTimerId);
  hideTimerId = window.setTimeout(hideToast, durationMs);
  return true;
}

/** Show a short message. While a warning is shown only an error takes its place; anything else waits. */
export function showToast(message: string, variant: ToastVariant = 'plain', durationMs = TOAST_DEFAULT_MS, link: ToastLink | null = null): boolean {
  /** Put this message on the page now. */
  const show = (): boolean => replaceToast(message, variant, durationMs, link);
  if (!isWarning || !ui.toast.visible || variant === 'error') return show();
  showWaiting = show;
  return true;
}

/** Show a warning that has to be read: it stays for its whole time, unless an error comes or endWarning is called. */
export function showWarning(message: string, durationMs: number): boolean {
  replaceToast(message, 'error', durationMs, null);
  isWarning = true;
  return true;
}

/** The warning is no longer true: do not wait for the end of its time. */
export function endWarning(): void {
  if (isWarning) hideToast();
}
