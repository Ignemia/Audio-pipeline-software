// The drawn and the actual line of the equalizer, as the app works them out.
import { ref } from 'vue';
import { API_PATHS } from '../constants/apiPaths';
import { connection } from './connection';
import { parseResponse, type EqResponse } from './eqView';
import { fetchData } from './wsHttp';

/** The backend's drawn and actual equalizer lines for the settings last sent. */
export const eqResponse = ref<EqResponse | null>(null);
/** True while there are no lines because the backend did not send them. */
export const eqResponseFailed = ref(false);

/** Take the lines of a reply; the last good ones stay when it has none. */
export function takeEqResponse(data: Record<string, unknown> | null): void {
  const parsed = parseResponse(data?.response);
  if (parsed) eqResponse.value = parsed;
  eqResponseFailed.value = eqResponse.value === null;
}

let eqResponseSerial = 0;

/** Fetch the lines for a newly opened equalizer popup. */
export async function refreshEqResponse(): Promise<void> {
  const serial = ++eqResponseSerial;
  eqResponse.value = null;
  eqResponseFailed.value = false;
  if (!connection.online) return;
  const data = await fetchData(`${API_PATHS.nodes}/eq`); // without it the plot shows the points and says so
  if (serial !== eqResponseSerial) return;
  if (!eqResponse.value) takeEqResponse(data);
}
