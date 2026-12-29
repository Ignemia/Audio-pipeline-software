// The push-to-talk signal of the speech gate, as the app reports it.
import { num } from './apiValues';
import { apiCall, dataOf, isSuccess } from './wsHttp';

export const HOOK_STATUS_URL = '/api/hooks/vad/status';

/** How many programs follow the signal; null when the app gives no answer. */
export async function requestHookClientCount(): Promise<number | null> {
  try {
    const res = await apiCall('GET', HOOK_STATUS_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    return data ? num(data.clients) : null;
  } catch {
    return null;
  }
}
