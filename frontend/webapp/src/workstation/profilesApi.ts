// First-start question "What do you mostly do?": the choices, the saved answer and applying one.
import { APP_NOT_RUNNING_TOAST, TOAST_LONG_MS, TOAST_NORMAL_MS } from '../constants/toastConstants';
import { reactive } from 'vue';
import { fetchDenoiseStatus } from './denoiseApi';
import { refillSettings } from './settingsSession';
import { applyHydratedSettings, refreshDspHealth, showToast } from './wsBridge';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';
import { refreshOutputRouting } from './wsOutputRouting';
import { closeReplacedNodePopup } from './wsPopup';

export const PROFILES_URL = '/api/profiles';
export const PROFILE_SKIPPED = 'skipped';

/** One answer to what the app is used for. */
export interface UsageProfile {
  id: string;
  title: string;
  text: string;
  asks_for_earbuds: boolean;
}

export const profileStore = reactive({
  open: false,
  busy: false,
  current: '',
  profiles: [] as UsageProfile[],
});

/** Read the choices and the saved answer into the store. */
async function loadProfiles(): Promise<boolean> {
  try {
    const res = await apiCall('GET', PROFILES_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data || !Array.isArray(data.profiles)) return false;
    profileStore.profiles = data.profiles as UsageProfile[];
    profileStore.current = String(data.current ?? '');
    return true;
  } catch {
    return false;
  }
}

/** Show the question, or a message when the app does not answer. */
export async function openProfiles(): Promise<boolean> {
  if (!(await loadProfiles())) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'choose a profile'), 'error');
    return false;
  }
  profileStore.open = true;
  return true;
}

/** Called once after the first load; asks only when the question was never answered. */
export async function askOnFirstStart(): Promise<boolean> {
  const isFirst = (await loadProfiles()) && profileStore.current === '';
  if (isFirst) profileStore.open = true;
  return isFirst;
}

/** Closing without a choice counts as "keep my settings", so the question does not come back. */
export async function closeProfiles(): Promise<boolean> {
  profileStore.open = false;
  if (profileStore.current !== '') return true;
  try {
    const res = await apiCall('POST', `${PROFILES_URL}/apply`, { profile: PROFILE_SKIPPED });
    if (isSuccess(res)) profileStore.current = PROFILE_SKIPPED;
    return isSuccess(res);
  } catch {
    return false;
  }
}

/** Apply a profile and show the settings it brought. */
export async function applyProfile(id: string, earbuds: boolean): Promise<boolean> {
  if (profileStore.busy) return false;
  profileStore.busy = true;
  try {
    const res = await apiCall('POST', `${PROFILES_URL}/apply`, { profile: id, earbuds });
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data) {
      showToast(messageOf(res, 'The profile could not be applied'), 'error', TOAST_LONG_MS);
      return false;
    }
    closeReplacedNodePopup();
    applyHydratedSettings(data.settings as Record<string, unknown>, (data.settings_status as Record<string, unknown>) || null);
    await refreshOutputRouting();
    refillSettings(); // an open Settings page shows the profile's values from now on
    void fetchDenoiseStatus();
    void refreshDspHealth(); // the new chain has another total delay
    await loadProfiles();
    showToast('Your microphone is set up. You can change everything later.', 'success', TOAST_NORMAL_MS);
    return true;
  } catch {
    showToast('The profile could not be applied (server unreachable)', 'error', TOAST_LONG_MS);
    return false;
  } finally {
    profileStore.busy = false;
  }
}
