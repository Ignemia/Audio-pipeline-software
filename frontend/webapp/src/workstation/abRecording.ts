// The A/B recording: the button with its time, and the number of takes at the Compare tab.
import { computed, reactive } from 'vue';
import { API_PATHS } from '../constants/apiPaths';
import { compareHash } from '../constants/appTabs';
import { REC_TIMER_MS } from '../constants/pollingConstants';
import { APP_NOT_RUNNING_TOAST, TOAST_RECORDING_LINK_MS } from '../constants/toastConstants';
import { record, recordOrNull } from './apiValues';
import { heardNameOf } from './auditionLabel';
import { connection } from './connection';
import { readServerState, type ServerState } from './serverState';
import { showToast } from './toast';
import { acceptedData, apiCall, dataOf, failureText, fetchData, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { reviewHref } from './wsState';

const MS_PER_SEC = 1000;

/** The recording that runs now, and how many takes there are. Only this module changes it. */
export const recording = reactive({
  isRecording: false,
  recStartEpochMs: 0,
  recLabel: '',
  recCount: 0,
});
let recTimerId: number | null = null;
let isTakeOwed = false; // the app still saves the last recording, because the disk is slow
let isRequestOpen = false;
let requestChanges = 0; // counts requests when sent and when answered, so that older states are dropped

export const recordLabel = computed(() => (recording.isRecording ? recording.recLabel || 'Stop 0:00' : 'Rec A/B'));
export const popupRecordLabel = computed(() => (recording.isRecording ? recording.recLabel || 'Stop 0:00' : 'Rec Solo A/B'));

/** Show whether a recording runs, and from now on its time; one that is already shown counts on. */
function showRecording(isRecording: boolean, recordedSec: number): void {
  if (!isRecording) stopRecTimer();
  else if (!recording.isRecording) startRecTimer(recordedSec);
  recording.isRecording = isRecording;
}

/** A mark for a question about the state that is sent now; adoptRecordingState wants it with the answer. */
export function recordingMark(): number {
  return requestChanges;
}

/** Take over what the app says about the recording, unless the button was pressed since the question. */
export function adoptRecordingState(state: ServerState, mark: number): boolean {
  if (isRequestOpen || mark !== requestChanges) return false;
  const hasEnded = recording.isRecording && !state.isRecording;
  const wasTakeOwed = isTakeOwed;
  showRecording(state.isRecording, state.recordedSec);
  isTakeOwed = state.isSavingRecording;
  if (isTakeOwed) {
    if (hasEnded) showToast('The recording has ended; the disk is slow to save it.');
  } else if (wasTakeOwed) void showLateTake();
  else if (hasEnded) void showEndedTake();
  return true;
}

/** After a request that went wrong: ask what really runs. Without an answer the page keeps what it shows. */
async function reviewRecording(): Promise<void> {
  const data = await fetchData(API_PATHS.state);
  if (!data) return;
  const state = readServerState(data);
  showRecording(state.isRecording, state.recordedSec);
  isTakeOwed = state.isSavingRecording;
}

/** Show how many takes there are. */
export function showRecordingCount(count: number): void {
  recording.recCount = count;
}

/** Read how many takes there are. */
export async function refreshRecordingCount(): Promise<number> {
  const data = await fetchData(API_PATHS.recordings);
  if (!data) return 0;
  showRecordingCount(Number(data.count || 0));
  return recording.recCount;
}

/** Count the recording time on the button, on from what is recorded already. */
function startRecTimer(recordedSec: number): void {
  stopRecTimer();
  recording.recStartEpochMs = Date.now() - recordedSec * MS_PER_SEC;
  /** Write the time recorded so far. */
  const tick = (): void => {
    const sec = Math.floor((Date.now() - recording.recStartEpochMs) / MS_PER_SEC);
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    recording.recLabel = `Stop ${mins}:${rem < 10 ? '0' : ''}${rem}`;
  };
  tick();
  recTimerId = window.setInterval(tick, REC_TIMER_MS);
}

/** Stop counting. */
function stopRecTimer(): void {
  if (recTimerId) window.clearInterval(recTimerId);
  recTimerId = null;
  recording.recLabel = '';
}

/** Start an A/B recording. */
async function startRecording(): Promise<boolean> {
  try {
    const res = await apiCall('POST', `${API_PATHS.recordings}/start`, {});
    if (!isSuccess(res)) {
      showToast(`The recording did not start. ${messageOf(res, REFUSED_TEXT)}`, 'error');
      await reviewRecording(); // one may run already
      return false;
    }
    showRecording(true, 0);
    const heard = record(dataOf(res)?.audition);
    const label = heardNameOf(heard.mode, heard.selected_node_ids, heard.label) || 'what you hear';
    showToast(`⏺ Recording: microphone and ${label}`, 'success');
    return true;
  } catch (err) {
    showToast(`The recording did not start. ${failureText(err)}`, 'error');
    await reviewRecording();
    return false;
  }
}

/** Say what was saved, with a link to the take. */
function showSavedTake(take: Record<string, unknown>): void {
  const href = compareHash(String(take.recording_id));
  reviewHref.value = href;
  const saved = heardNameOf(take.audition_mode, take.selected_node_ids, take.audition_label);
  const notice = typeof take.notice === 'string' ? `. ${take.notice}` : '';
  showToast(`✓ Saved ${saved} (${Number(take.duration_sec).toFixed(1)}s)${notice}`, 'success', TOAST_RECORDING_LINK_MS, {
    href,
    text: 'Open in Compare ↗',
  });
}

/** The newest take that this page has not counted yet; 'unread' when the list could not be read. */
async function readNewTake(): Promise<Record<string, unknown> | 'none' | 'unread'> {
  const known = recording.recCount;
  const data = await fetchData(API_PATHS.recordings);
  if (!data) return 'unread';
  showRecordingCount(Number(data.count || 0));
  const newest = Array.isArray(data.recordings) ? recordOrNull(data.recordings[0]) : null;
  return recording.recCount > known && newest ? newest : 'none';
}

/** Offer the take that the app ended by itself, with the reason; one stopped in another tab is offered there. */
async function showEndedTake(): Promise<void> {
  const take = await readNewTake();
  if (typeof take === 'object' && typeof take.notice === 'string') showSavedTake(take);
}

/** Offer the take that a slow disk held back, or say that it did not come. */
async function showLateTake(): Promise<void> {
  const take = await readNewTake();
  if (typeof take === 'object') showSavedTake(take);
  else showToast('The last recording could not be listed in Compare.', 'error');
}

/** Stop the recording and offer the take. */
async function stopRecording(): Promise<boolean> {
  try {
    const res = await apiCall('POST', `${API_PATHS.recordings}/stop`, {});
    const take = acceptedData(res);
    if (take) {
      showRecording(false, 0);
      await refreshRecordingCount();
      showSavedTake(take);
      return true;
    }
    await reviewRecording();
    const ended = recording.isRecording ? 'none' : await readNewTake();
    if (typeof ended === 'object') {
      showSavedTake(ended); // it ended just before the click
      return true;
    }
    if (ended === 'unread') showToast('The recording has ended, but the list of recordings could not be read. Look for it in Compare.', 'error');
    else showToast(`The recording was not saved properly. ${messageOf(res, REFUSED_TEXT)}`, 'error');
    return false;
  } catch (err) {
    showToast(`The recording could not be stopped. ${failureText(err)}`, 'error');
    await reviewRecording();
    return false;
  }
}

/** Start or stop an A/B recording; a click while the app still owes an answer does nothing. */
export async function toggleRecord(): Promise<boolean> {
  if (!connection.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'record'), 'error');
    return false;
  }
  if (isRequestOpen) return false;
  isRequestOpen = true;
  requestChanges += 1;
  try {
    return await (recording.isRecording ? stopRecording() : startRecording());
  } finally {
    requestChanges += 1;
    isRequestOpen = false;
  }
}
