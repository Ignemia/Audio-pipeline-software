// Model files on the server, for every panel that uses one. A download only ever starts from a button.
import { num, text } from './apiValues';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';

export const MODELS_URL = '/api/models';

export type DownloadState = 'idle' | 'running' | 'done' | 'failed';
const DOWNLOAD_STATES: readonly string[] = ['idle', 'running', 'done', 'failed'];

export interface ModelFileStatus {
  state: DownloadState;
  present: boolean;
  sha256Ok: boolean;
  sizeBytes: number;
  error: string;
  loaded: boolean;
}

export function downloadStateOf(value: unknown): DownloadState {
  return DOWNLOAD_STATES.includes(text(value)) ? (value as DownloadState) : 'idle';
}

export async function fetchModelFile(modelId: string): Promise<ModelFileStatus | null> {
  try {
    const res = await apiCall('GET', `${MODELS_URL}/${modelId}`);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data) return null;
    return {
      state: downloadStateOf(data.state),
      present: Boolean(data.present),
      sha256Ok: Boolean(data.sha256_ok),
      sizeBytes: num(data.size_bytes),
      error: text(data.error),
      loaded: Boolean(data.loaded),
    };
  } catch {
    return null;
  }
}

// Returns what went wrong, or an empty text.
export async function requestModelDownload(modelId: string): Promise<string> {
  try {
    const res = await apiCall('POST', `${MODELS_URL}/${modelId}/download`);
    return isSuccess(res) ? '' : messageOf(res, 'The download could not start');
  } catch {
    return 'The download could not start (server unreachable)';
  }
}
