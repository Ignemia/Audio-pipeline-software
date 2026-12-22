// Tells the user once that their settings were updated, or came from a newer version of the app.
import { showToast } from './wsBridge';
import { apiCall, dataOf, isSuccess } from './wsHttp';

const SEEN_KEY = 'ra.settings.notice';
const TOAST_MS = 15000;

function isNew(notice: string): boolean {
  try {
    if (window.localStorage.getItem(SEEN_KEY) === notice) return false;
    window.localStorage.setItem(SEEN_KEY, notice);
    return true;
  } catch {
    return true; // storage blocked: rather twice than never
  }
}

export async function showSettingsNotice(): Promise<boolean> {
  try {
    const res = await apiCall('GET', '/api/settings');
    const data = isSuccess(res) ? dataOf(res) : null;
    const status = data?.settings_status as Record<string, unknown> | undefined;
    const notice = typeof status?.notice === 'string' ? status.notice : '';
    if (!notice || !isNew(notice)) return false;
    return showToast(notice, 'info', TOAST_MS);
  } catch {
    return false;
  }
}
