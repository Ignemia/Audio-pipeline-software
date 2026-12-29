// The push-to-talk signal of the speech gate, as the app reports it.
import { API_PATHS } from '../constants/apiPaths';
import { num } from './apiValues';
import { fetchData } from './wsHttp';


/** How many programs follow the signal; null when the app gives no answer. */
export async function requestHookClientCount(): Promise<number | null> {
  const data = await fetchData(API_PATHS.hookStatus);
  return data ? num(data.clients) : null;
}
