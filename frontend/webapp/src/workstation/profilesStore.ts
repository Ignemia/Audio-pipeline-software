// First-start question "What do you mostly do?": the dialog, the saved answer and applying one.
import { APP_NOT_RUNNING_TOAST, TOAST_LONG_MS, TOAST_NORMAL_MS } from '../constants/toastConstants';
import { reactive } from 'vue';
import { applyReplacedSettings } from './applyReplacedSettings';
import { refreshDenoiseStatus } from './denoiseStore';
import { postProfileChoice, requestProfiles, type UsageProfile } from './profilesApi';
import { settingsLine } from './requestLine';
import { isSaved, tellNotLive } from './savedNotLive';
import { pollServerState } from './statePoll';
import { showToast } from './toast';
import { openAppTab } from './useAppTab';
import { dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';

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

/** Leave the settings and ask what the app is used for. Unsaved changes wait until a profile is applied. */
export function askForUsage(): void {
  openAppTab('graph');
  void openProfiles();
}

/** Called once after the first load; asks only when the question was never answered. */
export async function askOnFirstStart(): Promise<boolean> {
  const isFirst = (await loadProfiles()) && profileStore.current === '';
  if (isFirst) profileStore.open = true;
  return isFirst;
}

/** Say that the app did not note the answer. */
function tellNotSkipped(reason: string): false {
  showToast(`Your answer was not saved, so the question comes back at the next start. ${reason}`, 'error', TOAST_LONG_MS);
  return false;
}

/**
 * Closing without a choice counts as "keep my settings", so the question does not come back. While a
 * chosen profile is still being applied, that is the answer.
 */
export async function skipProfiles(): Promise<boolean> {
  profileStore.open = false;
  if (profileStore.current !== '' || profileStore.busy) return true;
  try {
    const res = await postProfileChoice({ profile: PROFILE_SKIPPED });
    if (!isSuccess(res)) return tellNotSkipped(messageOf(res, REFUSED_TEXT));
    profileStore.current = PROFILE_SKIPPED;
    return true;
  } catch (err) {
    return tellNotSkipped(failureText(err));
  }
}

/** Apply a profile and show the settings it brought. */
export async function applyProfile(id: string, earbuds: boolean): Promise<boolean> {
  if (profileStore.busy) return false;
  profileStore.busy = true;
  try {
    const res = await settingsLine(() => postProfileChoice({ profile: id, earbuds }));
    const data = dataOf(res);
    if (!data || !isSaved(res)) {
      showToast(messageOf(res, 'The profile could not be applied'), 'error', TOAST_LONG_MS);
      return false;
    }
    await applyReplacedSettings(data);
    void refreshDenoiseStatus();
    void pollServerState(); // the new chain has another total delay
    await loadProfiles();
    if (!tellNotLive(res)) showToast('Your microphone is set up. You can change everything later.', 'success', TOAST_NORMAL_MS);
    return isSuccess(res);
  } catch {
    showToast('The profile could not be applied. The app does not answer.', 'error', TOAST_LONG_MS);
    return false;
  } finally {
    profileStore.busy = false;
  }
}
