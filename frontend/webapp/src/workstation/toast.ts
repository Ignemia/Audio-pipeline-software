// The short messages at the edge of the window.
import { TOAST_DEFAULT_MS } from '../constants/toastConstants';
import { ui, type ToastLink, type ToastVariant } from './wsState';

let hideTimerId: number | null = null;

/** Show a short message. */
export function showToast(message: string, variant: ToastVariant = 'plain', durationMs = TOAST_DEFAULT_MS, link: ToastLink | null = null): boolean {
  ui.toast.message = String(message);
  ui.toast.variant = variant;
  ui.toast.link = link;
  ui.toast.visible = true;
  if (hideTimerId) window.clearTimeout(hideTimerId);
  hideTimerId = window.setTimeout(() => {
    ui.toast.visible = false;
  }, durationMs);
  return true;
}
