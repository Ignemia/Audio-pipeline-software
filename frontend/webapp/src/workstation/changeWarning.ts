// What went wrong beside a change that is in use, for example that it could not be saved.
import { TOAST_LONG_MS } from '../constants/toastConstants';
import { text } from './apiValues';
import { showToast } from './toast';
import { dataOf, type ApiResult } from './wsHttp';

/** The warning of an answer; empty when all went well. */
export function warningOf(res: ApiResult): string {
  return text(dataOf(res)?.warning);
}

/** Show the warning of an answer; false when there is none. */
export function tellChangeWarning(res: ApiResult): boolean {
  const warning = warningOf(res);
  return warning !== '' && showToast(warning, 'error', TOAST_LONG_MS);
}
