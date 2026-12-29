// What the page says when the app does not answer a change.
import { NO_ANSWER_PREVIEW_TOAST, NO_ANSWER_TOAST, TOAST_LONG_MS } from '../constants/toastConstants';
import { showToast } from './toast';
import { ui } from './wsState';

/** Say that a save got no answer, so the change is lost. */
export function tellChangeLost(): false {
  showToast(NO_ANSWER_TOAST, 'error', TOAST_LONG_MS);
  return false;
}

/** Say that a preview got no answer; the message about a lost change stays. */
export function tellPreviewUnanswered(): false {
  if (ui.toast.visible && ui.toast.message === NO_ANSWER_TOAST) return false;
  showToast(NO_ANSWER_PREVIEW_TOAST, 'error', TOAST_LONG_MS);
  return false;
}
