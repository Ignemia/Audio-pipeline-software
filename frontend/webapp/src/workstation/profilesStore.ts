// First-start question "What do you mostly do?", and applying a setup.
import { NO_ANSWER_PREVIEW_TOAST, TOAST_LONG_MS, TOAST_NORMAL_MS } from '../constants/toastConstants';
import { applyReplacedSettings, replaceSettings } from './applyReplacedSettings';
import { refreshDenoiseStatus } from './denoiseStore';
import { loadProfiles, PROFILE_SKIPPED, profileStore } from './profileList';
import { postProfileChoice } from './profilesApi';
import { isSaved, tellNotLive } from './savedNotLive';
import { pollServerState } from './statePoll';
import { showToast } from './toast';
import { dataOf, failureText, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';

/** Called once after the first load; asks only when the question was never answered. */
export async function askOnFirstStart(): Promise<boolean> {
  const isFirst = (await loadProfiles()) && profileStore.current === '';
  if (isFirst) profileStore.open = true;
  return isFirst;
}

/** Note that the user keeps their settings; `lead` starts the message when that does not work. */
async function keepOwnSettings(lead: string): Promise<boolean> {
  let reason: string;
  try {
    const res = await postProfileChoice({ profile: PROFILE_SKIPPED });
    if (isSuccess(res)) {
      profileStore.current = PROFILE_SKIPPED;
      return true;
    }
    reason = messageOf(res, REFUSED_TEXT);
  } catch (err) {
    reason = failureText(err);
  }
  showToast(`${lead} ${reason}`, 'error', TOAST_LONG_MS);
  return false;
}

/**
 * Closing without a choice counts as "keep my settings", so the question does not come back. While a
 * chosen profile is still being applied, that is the answer.
 */
export async function skipProfiles(): Promise<boolean> {
  profileStore.open = false;
  if (profileStore.current !== '' || profileStore.busy) return true;
  return keepOwnSettings('Your answer was not saved, so the question comes back at the next start.');
}

/** Apply a profile and show the settings it brought. Success is not told while `isQuiet` says so. */
export async function applyProfile(id: string, earbuds: boolean, isQuiet: () => boolean = () => false): Promise<boolean> {
  if (profileStore.busy) return false;
  profileStore.busy = true;
  try {
    const res = await replaceSettings(() => postProfileChoice({ profile: id, earbuds }), applyReplacedSettings);
    if (!dataOf(res) || !isSaved(res)) {
      showToast(messageOf(res, 'The setup could not be applied'), 'error', TOAST_LONG_MS);
      return false;
    }
    void refreshDenoiseStatus();
    void pollServerState(); // the new chain has another total delay
    await loadProfiles();
    if (!tellNotLive(res) && !isQuiet()) showToast('Your microphone is set up. You can change everything later.', 'success', TOAST_NORMAL_MS);
    return isSuccess(res);
  } catch {
    showToast(`The setup could not be applied. ${NO_ANSWER_PREVIEW_TOAST}`, 'error', TOAST_LONG_MS);
    return false;
  } finally {
    profileStore.busy = false;
  }
}

/** OK on the Settings page: apply the chosen setup, or note that the user goes on with their own settings. */
export async function chooseProfile(id: string, earbuds: boolean, isQuiet: () => boolean): Promise<boolean> {
  return id === PROFILE_SKIPPED ? keepOwnSettings('The choice "Custom" was not saved.') : applyProfile(id, earbuds, isQuiet);
}
