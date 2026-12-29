// The A/B recording: the button with its time, and the number of takes at the Compare tab.
import { computed, reactive } from 'vue';
import { API_PATHS } from '../constants/apiPaths';
import { compareHash } from '../constants/appTabs';
import { APP_NOT_RUNNING_TOAST, TOAST_RECORDING_LINK_MS } from '../constants/toastConstants';
import { record } from './apiValues';
import { heardNameOf } from './auditionLabel';
import { connection } from './connection';
import { showToast } from './toast';
import { acceptedData, apiCall, dataOf, failureText, fetchData, isSuccess, messageOf, REFUSED_TEXT } from './wsHttp';
import { reviewHref } from './wsState';

/** The recording that runs now, and how many takes there are. Only this module changes it. */
export const recording = reactive({
  isRecording: false,
  recStartEpochMs: 0,
  recLabel: '',
  recCount: 0,
});
let recTimerId: number | null = null;

export const recordLabel = computed(() => (recording.isRecording ? recording.recLabel || 'Stop 0:00' : 'Rec A/B'));
export const popupRecordLabel = computed(() => (recording.isRecording ? recording.recLabel || 'Stop 0:00' : 'Rec Solo A/B'));

/** Take over whether the app says that a recording runs. */
export function adoptRecordingState(isRecording: boolean): void {
  recording.isRecording = isRecording;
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

/** Count the recording time on the button. */
function startRecTimer(): void {
  stopRecTimer();
  /** Write the time recorded so far. */
  const tick = (): void => {
    const sec = Math.floor((Date.now() - recording.recStartEpochMs) / 1000);
    const mins = Math.floor(sec / 60);
    const rem = sec % 60;
    recording.recLabel = `Stop ${mins}:${rem < 10 ? '0' : ''}${rem}`;
  };
  recTimerId = window.setInterval(tick, 250);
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
      return false;
    }
    recording.isRecording = true;
    recording.recStartEpochMs = Date.now();
    startRecTimer();
    const heard = record(dataOf(res)?.audition);
    const label = heardNameOf(heard.mode, heard.selected_node_ids, heard.label) || 'Selected Monitor';
    showToast(`⏺ Recording Raw Mic + ${label} (monitor keeps playing)`, 'success');
    return true;
  } catch (err) {
    showToast(`The recording did not start. ${failureText(err)}`, 'error');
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

/** Stop the recording and offer the take. */
async function stopRecording(): Promise<boolean> {
  try {
    const res = await apiCall('POST', `${API_PATHS.recordings}/stop`, {});
    recording.isRecording = false;
    stopRecTimer();
    await refreshRecordingCount();
    const take = acceptedData(res);
    if (take) showSavedTake(take);
    else showToast(`The recording was not saved properly. ${messageOf(res, REFUSED_TEXT)}`, 'error');
    return take !== null;
  } catch (err) {
    recording.isRecording = false;
    stopRecTimer();
    showToast(`The recording could not be stopped. ${failureText(err)}`, 'error');
    return false;
  }
}

/** Start or stop an A/B recording. */
export async function toggleRecord(): Promise<boolean> {
  if (!connection.online) {
    showToast(APP_NOT_RUNNING_TOAST.replace('{action}', 'record'), 'error');
    return false;
  }
  return recording.isRecording ? stopRecording() : startRecording();
}
