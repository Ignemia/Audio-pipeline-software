// Tells the user once that their settings were updated, or came from a newer version of the app.
import { API_PATHS } from '../constants/apiPaths';
import { TOAST_NOTICE_MS } from '../constants/toastConstants';
import { readStored, writeStored } from './safeStorage';
import { showToast } from './wsBridge';
import { apiCall, dataOf, isSuccess } from './wsHttp';

const SEEN_KEY = 'ra.settings.notice';

/** Marks the notice as seen; true for the first claim only. With storage blocked: rather twice than never. */
function claimNotice(notice: string): boolean {
  if (readStored(SEEN_KEY) === notice) return false;
  writeStored(SEEN_KEY, notice);
  return true;
}

/** Show the server's settings notice once; true when it was shown. */
export async function showSettingsNotice(): Promise<boolean> {
  try {
    const res = await apiCall('GET', API_PATHS.settings);
    const data = isSuccess(res) ? dataOf(res) : null;
    const status = data?.settings_status as Record<string, unknown> | undefined;
    const notice = typeof status?.notice === 'string' ? status.notice : '';
    if (!notice || !claimNotice(notice)) return false;
    return showToast(notice, 'plain', TOAST_NOTICE_MS);
  } catch {
    return false;
  }
}
