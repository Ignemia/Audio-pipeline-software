// The recorded takes of Compare: read the list, open one of them, delete one, and leave.
import { API_PATHS } from '../constants/apiPaths.ts';
import type { RecordingTake } from '../types/review';
import { apiCall, failureText, fetchData, isSuccess, messageOf, REFUSED_TEXT } from '../workstation/wsHttp.ts';
import { comparePlayer } from './comparePlayer.ts';
import { NO_SOUND_OUTPUT, NOT_DELETED } from './ReviewConstants.ts';
import { review } from './reviewState.ts';

let visit = 0; // a list that arrives after Compare was left opens nothing
let listSerial = 0; // the newest reading of the list; an older answer is dropped

/** Why no take is open: the list is still read, the app does not answer, or there is none. */
export function missingTakeReason(): 'loading' | 'unreachable' | 'none' {
  if (review.loadError) return 'unreachable';
  return review.isListed ? 'none' : 'loading';
}

/** No take is open any more, and its sound is dropped. */
function closeTake(): void {
  review.selectedTake = null;
  comparePlayer.unload();
}

/**
 * Read the list of takes; false when the server does not answer or the list is read again meanwhile.
 * With an empty list no take stays open.
 */
async function loadTakeList(): Promise<boolean> {
  const serial = ++listSerial;
  const data = await fetchData(API_PATHS.recordings);
  if (serial !== listSerial) return false;
  review.loadError = !data;
  if (!data) return false;
  review.isListed = true;
  review.takes = Array.isArray(data.recordings) ? (data.recordings as RecordingTake[]) : [];
  if (review.takes.length === 0) closeTake();
  return true;
}

/** Select a take and load both of its tracks. */
export async function selectTake(take: RecordingTake): Promise<boolean> {
  comparePlayer.unload();
  review.selectedTake = take;
  if (!comparePlayer.wake()) {
    review.soundProblem = NO_SOUND_OUTPUT;
    return false;
  }
  return comparePlayer.load(take);
}

/** Open the preferred take if it is in the list, else the open one, else the first. One that is held stays as it is. */
async function chooseTake(preferredId: string | null): Promise<boolean> {
  const targetId = preferredId || review.selectedTake?.recording_id;
  const found = review.takes.find((take) => take.recording_id === targetId) || review.takes[0];
  if (!found) return false;
  if (!comparePlayer.isHolding(found)) return selectTake(found);
  review.selectedTake = found;
  return true;
}

/** Read the list of takes and open one of them, the preferred one if it is there. */
export async function refreshTakes(preferredId: string | null = null): Promise<boolean> {
  const ownVisit = visit;
  review.deleteProblem = '';
  try {
    if (!(await loadTakeList()) || ownVisit !== visit) return false;
    await chooseTake(preferredId);
    return true;
  } catch {
    review.loadError = true;
    return false;
  }
}

/** Delete a take and show the list without it; an open take that stays is not touched. */
export async function deleteTake(recId: string): Promise<boolean> {
  const ownVisit = visit;
  review.deleteProblem = '';
  try {
    const res = await apiCall('DELETE', `${API_PATHS.recordings}/${encodeURIComponent(recId)}`);
    if (!isSuccess(res)) {
      review.deleteProblem = `${NOT_DELETED} ${messageOf(res, REFUSED_TEXT)}`;
      return false;
    }
    if (review.selectedTake?.recording_id === recId) closeTake();
    const isListed = await loadTakeList();
    if (isListed && !review.selectedTake && ownVisit === visit) await chooseTake(null);
    return true;
  } catch (err) {
    review.deleteProblem = `${NOT_DELETED} ${failureText(err)}`;
    return false;
  }
}

/** Leaving Compare: stop, free both decoded tracks and let the sound device rest until the next take. */
export function leaveCompare(): void {
  visit += 1;
  comparePlayer.release();
}
