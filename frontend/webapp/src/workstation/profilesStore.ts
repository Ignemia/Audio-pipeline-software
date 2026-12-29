// First-start question "What do you mostly do?": the dialog, the saved answer and applying one.
import { APP_NOT_RUNNING_TOAST, TOAST_LONG_MS, TOAST_NORMAL_MS } from '../constants/toastConstants';
import { reactive } from 'vue';
import { refreshDenoiseStatus } from './denoiseStore';
import { postProfileChoice, requestProfiles, type UsageProfile } from './profilesApi';
import { refillSettings } from './settingsSession';
import { applyHydratedSettings, pollServerState, showToast } from './wsBridge';
import { dataOf, isSuccess, messageOf } from './wsHttp';
import { refreshOutputRouting } from './wsOutputRouting';
import { closeReplacedNodePopup } from './wsPopup';

export const PROFILE_SKIPPED = 'skipped';

export const profileStore = reactive({
  open: false,
  busy: false,
  current: '',
  profiles: [] as UsageProfile[],
});

/** Read the choices and the saved answer into the store. */
async function loadProfiles(): Promise<boolean> {
  const listing = await requestProfiles();
  if (!listing) return false;
  profileStore.profiles = listing.profiles;
  profileStore.current = listing.current;
  return true;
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
export async function skipProfiles(): Promise<boolean> {
  profileStore.open = false;
  if (profileStore.current !== '') return true;
  try {
    const res = await postProfileChoice({ profile: PROFILE_SKIPPED });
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
    const res = await postProfileChoice({ profile: id, earbuds });
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data) {
      showToast(messageOf(res, 'The profile could not be applied'), 'error', TOAST_LONG_MS);
      return false;
    }
    closeReplacedNodePopup();
    applyHydratedSettings(data.settings as Record<string, unknown>, (data.settings_status as Record<string, unknown>) || null);
    await refreshOutputRouting();
    refillSettings(); // an open Settings page shows the profile's values from now on
    void refreshDenoiseStatus();
    void pollServerState(); // the new chain has another total delay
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
