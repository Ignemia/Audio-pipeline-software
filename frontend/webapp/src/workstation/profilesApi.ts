// First-start question "What do you mostly do?": the choices, the saved answer and applying one.
import { CHAIN_DELAY_POLL_MS } from '../constants/pollingConstants';
import { TOAST_LONG_MS, TOAST_NORMAL_MS } from '../constants/toastConstants';
import { reactive } from 'vue';
import { num } from './apiValues';
import { fetchDenoiseStatus } from './denoiseApi';
import { createPoller } from './polling';
import { applyHydratedSettings, showToast } from './wsBridge';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';
import { refreshOutputRouting } from './wsOutputRouting';

export const PROFILES_URL = '/api/profiles';
export const PROFILE_SKIPPED = 'skipped';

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
  delayMs: 0,
  profiles: [] as UsageProfile[],
});
const delayPoller = createPoller(() => loadProfiles(), CHAIN_DELAY_POLL_MS);

/** Read the choices, the saved answer and the chain delay into the store. */
async function loadProfiles(): Promise<boolean> {
  try {
    const res = await apiCall('GET', PROFILES_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data || !Array.isArray(data.profiles)) return false;
    profileStore.profiles = data.profiles as UsageProfile[];
    profileStore.current = String(data.current ?? '');
    profileStore.delayMs = num(data.delay_ms);
    return true;
  } catch {
    return false;
  }
}

/** Show or hide the question; the delay is only polled while it shows. */
function setOpen(open: boolean): void {
  profileStore.open = open;
  if (open) delayPoller.start();
  else delayPoller.stop();
}

/** Show the question, or a message when the app does not answer. */
export async function openProfiles(): Promise<boolean> {
  if (!(await loadProfiles())) {
    showToast('The app is not running. Start it to choose a profile.', 'error');
    return false;
  }
  setOpen(true);
  return true;
}

// Called once after the first load; asks only when the question was never answered.
export async function askOnFirstStart(): Promise<boolean> {
  const isFirst = (await loadProfiles()) && profileStore.current === '';
  if (isFirst) setOpen(true);
  return isFirst;
}

// Closing without a choice counts as "keep my settings", so the question does not come back.
export async function closeProfiles(): Promise<boolean> {
  setOpen(false);
  if (profileStore.current !== '') return true;
  const res = await apiCall('POST', `${PROFILES_URL}/apply`, { profile: PROFILE_SKIPPED });
  if (isSuccess(res)) profileStore.current = PROFILE_SKIPPED;
  return isSuccess(res);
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
    applyHydratedSettings(data.settings as Record<string, unknown>, (data.settings_status as Record<string, unknown>) || null);
    void refreshOutputRouting();
    void fetchDenoiseStatus();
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
