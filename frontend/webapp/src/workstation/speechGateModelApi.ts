// Silero model status + explicit download (plan 13-001d) and the VAD hook client count (13-003 O3).
import { computed, reactive } from 'vue';
import { num } from './apiValues';
import { fetchModelFile, requestModelDownload, type ModelFileStatus } from './modelsApi';
import { apiCall, dataOf, isSuccess } from './wsHttp';

const SILERO_MODEL_ID = 'silero';
export const HOOK_STATUS_URL = '/api/hooks/vad/status';

export const speechGateModel = reactive({
  status: { state: 'idle', present: false, sha256Ok: false, sizeBytes: 0, error: '', loaded: false } as ModelFileStatus,
  known: false,
  hookClients: 0,
  hookKnown: false,
  message: '',
});

/** The Silero model has to be downloaded first. */
export const isModelMissing = computed(() => speechGateModel.known && !(speechGateModel.status.present && speechGateModel.status.sha256Ok));

/** Read whether the speech model file is there. */
export async function fetchModelStatus(): Promise<boolean> {
  const status = await fetchModelFile(SILERO_MODEL_ID);
  if (!status) return false;
  speechGateModel.status = status;
  speechGateModel.known = true;
  return true;
}

/** Ask the app to fetch the speech model; false when it cannot start. */
export async function startModelDownload(): Promise<boolean> {
  speechGateModel.message = await requestModelDownload(SILERO_MODEL_ID);
  await fetchModelStatus();
  return speechGateModel.message === '';
}

/** Read the programs that follow the push-to-talk signal. */
export async function fetchHookClients(): Promise<boolean> {
  try {
    const res = await apiCall('GET', HOOK_STATUS_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data) return false;
    speechGateModel.hookClients = num(data.clients);
    speechGateModel.hookKnown = true;
    return true;
  } catch {
    return false;
  }
}
