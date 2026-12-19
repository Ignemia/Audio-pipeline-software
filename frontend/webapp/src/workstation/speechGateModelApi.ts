// Silero model status + explicit download (plan 13-001d) and the VAD hook client count (13-003 O3).
// The download is only ever started by the button: nothing here runs implicitly.
import { reactive } from 'vue';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';

export const MODEL_STATUS_URL = '/api/models/silero';
export const MODEL_DOWNLOAD_URL = '/api/models/silero/download';
export const HOOK_STATUS_URL = '/api/hooks/vad/status';
export const MODEL_POLL_MS = 1000;
export const HOOK_POLL_MS = 3000;

export type ModelDownloadState = 'idle' | 'running' | 'done' | 'failed';

export interface ModelStatus {
  state: ModelDownloadState;
  present: boolean;
  sha256Ok: boolean;
  sizeBytes: number;
  error: string;
  loaded: boolean;
}

export const speechGateModel = reactive({
  status: { state: 'idle', present: false, sha256Ok: false, sizeBytes: 0, error: '', loaded: false } as ModelStatus,
  known: false,
  hookClients: 0,
  hookKnown: false,
  message: '',
});

function parseStatus(data: Record<string, unknown> | null): ModelStatus | null {
  if (!data) return null;
  const state = data.state;
  const valid = state === 'idle' || state === 'running' || state === 'done' || state === 'failed';
  return {
    state: valid ? (state as ModelDownloadState) : 'idle',
    present: Boolean(data.present),
    sha256Ok: Boolean(data.sha256_ok),
    sizeBytes: Number(data.size_bytes) || 0,
    error: typeof data.error === 'string' ? data.error : '',
    loaded: Boolean(data.loaded),
  };
}

export async function fetchModelStatus(): Promise<boolean> {
  try {
    const res = await apiCall('GET', MODEL_STATUS_URL);
    const parsed = isSuccess(res) ? parseStatus(dataOf(res)) : null;
    if (!parsed) return false;
    speechGateModel.status = parsed;
    speechGateModel.known = true;
    return true;
  } catch {
    return false;
  }
}

export async function startModelDownload(): Promise<boolean> {
  try {
    const res = await apiCall('POST', MODEL_DOWNLOAD_URL);
    speechGateModel.message = isSuccess(res) ? '' : messageOf(res, 'Model download could not start');
    await fetchModelStatus();
    return isSuccess(res);
  } catch {
    speechGateModel.message = 'Model download could not start (server unreachable)';
    return false;
  }
}

export async function fetchHookClients(): Promise<boolean> {
  try {
    const res = await apiCall('GET', HOOK_STATUS_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data) return false;
    speechGateModel.hookClients = Number(data.clients) || 0;
    speechGateModel.hookKnown = true;
    return true;
  } catch {
    return false;
  }
}
