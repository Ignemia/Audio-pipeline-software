// How many recordings there are, for the count at the Compare tab.
import { API_PATHS } from '../constants/apiPaths';
import { fetchData } from './wsHttp';
import { bridge } from './wsState';

/** Read how many takes there are. */
export async function refreshRecordingCount(): Promise<number> {
  const data = await fetchData(API_PATHS.recordings);
  if (!data) return 0;
  bridge.recCount = Number(data.count || 0);
  return bridge.recCount;
}
