// The push-to-talk signal of the speech gate, as the app reports it.
import { API_PATHS } from '../constants/apiPaths';
import { num } from './apiValues';
import { apiCall, dataOf, isSuccess } from './wsHttp';


/** How many programs follow the signal; null when the app gives no answer. */
export async function requestHookClientCount(): Promise<number | null> {
  try {
    const res = await apiCall('GET', API_PATHS.hookStatus);
    const data = isSuccess(res) ? dataOf(res) : null;
    return data ? num(data.clients) : null;
  } catch {
    return null;
  }
}
