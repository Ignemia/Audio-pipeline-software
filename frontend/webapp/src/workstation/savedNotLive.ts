// Settings the app saved although the running sound did not take all of them (it answers with an error).
import { record, recordOrNull } from './apiValues';
import { dataOf, isSuccess, messageOf, type ApiResult } from './wsHttp';

/** What to tell the user about such an answer; null for any other one. */
export function savedNotLiveText(res: ApiResult): string | null {
  const data = dataOf(res);
  if (isSuccess(res) || !recordOrNull(data?.settings)) return null;
  const { warnings } = record(data?.hydration);
  const reasons = Array.isArray(warnings) ? warnings.map(String).join('. ') : '';
  return `The settings were saved, but the sound does not use all of them yet. ${reasons || messageOf(res, '')}`.trim();
}
