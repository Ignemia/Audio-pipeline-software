// Model files on the server, for every panel that uses one. A download only ever starts from a button.
import { API_PATHS } from '../constants/apiPaths';
import { list, num, text } from './apiValues';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';


const DOWNLOAD_STATES = ['idle', 'running', 'done', 'failed'] as const;
/** How far the download of a model file is. */
export type DownloadState = (typeof DOWNLOAD_STATES)[number];

/** What the app knows about one model file. */
export interface ModelFileStatus {
  state: DownloadState;
  present: boolean;
  sha256Ok: boolean;
  sizeBytes: number;
  error: string;
  loaded: boolean;
}

/** The download state in a server value; unknown values count as idle. */
export function downloadStateOf(value: unknown): DownloadState {
  return (DOWNLOAD_STATES as readonly string[]).includes(text(value)) ? (value as DownloadState) : 'idle';
}

/** Size of a model file as the panels show it. */
export function modelSize(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/** Turn one server entry into a model file status. */
function parseModelFile(data: Record<string, unknown>): ModelFileStatus {
  return {
    state: downloadStateOf(data.state),
    present: Boolean(data.present),
    sha256Ok: Boolean(data.sha256_ok),
    sizeBytes: num(data.size_bytes),
    error: text(data.error),
    loaded: Boolean(data.loaded),
  };
}

/** One model file by its id; null when the server does not answer. */
export async function fetchModelFile(modelId: string): Promise<ModelFileStatus | null> {
  try {
    const res = await apiCall('GET', `${API_PATHS.models}/${modelId}`);
    const data = isSuccess(res) ? dataOf(res) : null;
    return data ? parseModelFile(data) : null;
  } catch {
    return null;
  }
}

/** Every model file by its id, in one request; empty when the server does not answer. */
export async function fetchModelFiles(): Promise<Map<string, ModelFileStatus>> {
  try {
    const res = await apiCall('GET', API_PATHS.models);
    const data = isSuccess(res) ? dataOf(res) : null;
    return new Map(list(data?.models).map((item) => [text(item.id), parseModelFile(item)]));
  } catch {
    return new Map();
  }
}

/** Whether a download started, or why not. */
export type DownloadReply = { ok: true } | { ok: false; error: string };

/** Ask the server to start the download of one model file. */
export async function requestModelDownload(modelId: string): Promise<DownloadReply> {
  try {
    const res = await apiCall('POST', `${API_PATHS.models}/${modelId}/download`);
    if (isSuccess(res)) return { ok: true };
    return { ok: false, error: messageOf(res, 'The download could not start') };
  } catch {
    return { ok: false, error: 'The download could not start (server unreachable)' };
  }
}
