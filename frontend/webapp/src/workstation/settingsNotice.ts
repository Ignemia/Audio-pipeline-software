// Tells the user once that their settings were updated, or came from a newer version of the app.
import { TOAST_NOTICE_MS } from '../constants/toastConstants';
import { showToast } from './wsBridge';
import { apiCall, dataOf, isSuccess } from './wsHttp';

const SEEN_KEY = 'ra.settings.notice';

/** Marks the notice as seen; true for the first claim only. */
function claimNotice(notice: string): boolean {
  try {
    if (window.localStorage.getItem(SEEN_KEY) === notice) return false;
    window.localStorage.setItem(SEEN_KEY, notice);
    return true;
  } catch {
    return true; // storage blocked: rather twice than never
  }
}

/** Show the server's settings notice once; true when it was shown. */
export async function showSettingsNotice(): Promise<boolean> {
  try {
    const res = await apiCall('GET', '/api/settings');
    const data = isSuccess(res) ? dataOf(res) : null;
    const status = data?.settings_status as Record<string, unknown> | undefined;
    const notice = typeof status?.notice === 'string' ? status.notice : '';
    if (!notice || !claimNotice(notice)) return false;
    return showToast(notice, 'plain', TOAST_NOTICE_MS);
  } catch {
    return false;
  }
}
