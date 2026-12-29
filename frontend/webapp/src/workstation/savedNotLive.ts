// Settings the app saved although the running sound did not take all of them. It says so in an error answer
// or, when only a part is missing, in the warnings of a good one.
import { TOAST_LONG_MS } from '../constants/toastConstants';
import { record, recordOrNull } from './apiValues';
import { tellChangeWarning, warningOf } from './changeWarning';
import { showToast } from './toast';
import { dataOf, isSuccess, messageOf, type ApiResult } from './wsHttp';

/** What to tell the user about such an answer; null for any other one. */
export function savedNotLiveText(res: ApiResult): string | null {
  const data = dataOf(res);
  if (!recordOrNull(data?.settings)) return null;
  const { warnings } = record(data?.hydration);
  const unused = Array.isArray(warnings) ? warnings.map(String) : [];
  if (isSuccess(res) && unused.length === 0) return null;
  const reasons = [...unused, warningOf(res)].filter(Boolean).join('. ');
  return `The settings were saved, but the sound does not use all of them yet. ${reasons || messageOf(res, '')}`.trim();
}

/** True for an answer whose settings the app has saved, whether the sound uses them or not. */
export function isSaved(res: ApiResult): boolean {
  return isSuccess(res) || savedNotLiveText(res) !== null;
}

/** Tell the user what did not work, in place of the message that all went well; false when there is nothing to tell. */
export function tellNotLive(res: ApiResult): boolean {
  const notLive = savedNotLiveText(res);
  return notLive === null ? tellChangeWarning(res) : showToast(notLive, 'error', TOAST_LONG_MS);
}
