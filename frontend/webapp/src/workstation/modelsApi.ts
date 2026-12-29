// Model files on the server, for every panel that uses one. A download only ever starts from a button.
import { API_PATHS } from '../constants/apiPaths';
import { NO_ANSWER_PREVIEW_TOAST } from '../constants/toastConstants';
import { list, num, text } from './apiValues';
import { apiCall, fetchData, isSuccess, messageOf } from './wsHttp';


const DOWNLOAD_STATES = ['idle', 'running', 'cancelling', 'done', 'failed'] as const;
/** How far the download of a model file is. */
export type DownloadState = (typeof DOWNLOAD_STATES)[number];

/** What the app knows about one model file. */
export interface ModelFileStatus {
  state: DownloadState;
  present: boolean;
  sha256Ok: boolean;
  sizeBytes: number;
  /** What a download of the model loads. */
  downloadBytes: number;
  error: string;
  loaded: boolean;
}

/** The download state in a server value; unknown values count as idle. */
export function downloadStateOf(value: unknown): DownloadState {
  return (DOWNLOAD_STATES as readonly string[]).includes(text(value)) ? (value as DownloadState) : 'idle';
}

/** True while the app works on a download: it goes on, or it was cancelled and ends just now. */
export function isDownloadActive(state: DownloadState): boolean {
  return state === 'running' || state === 'cancelling';
}

/** Size of a model file as the panels show it. */
export function modelSize(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/** What stands beside a model while it is downloaded; without a size when the app does not know it. */
export function downloadingText(bytes: number): string {
  return bytes > 0 ? `Downloading… (${modelSize(bytes)})` : 'Downloading…';
}

/** Turn one server entry into a model file status. */
function parseModelFile(data: Record<string, unknown>): ModelFileStatus {
  return {
    state: downloadStateOf(data.state),
    present: Boolean(data.present),
    sha256Ok: Boolean(data.sha256_ok),
    sizeBytes: num(data.size_bytes),
    downloadBytes: num(data.download_bytes),
    error: text(data.error),
    loaded: Boolean(data.loaded),
  };
}

/** One model file by its id; null when the server does not answer. */
export async function fetchModelFile(modelId: string): Promise<ModelFileStatus | null> {
  const data = await fetchData(`${API_PATHS.models}/${modelId}`);
  return data ? parseModelFile(data) : null;
}

/** Every model file by its id, in one request; empty when the server does not answer. */
export async function fetchModelFiles(): Promise<Map<string, ModelFileStatus>> {
  const data = await fetchData(API_PATHS.models);
  return new Map(list(data?.models).map((item) => [text(item.id), parseModelFile(item)]));
}

/** Whether a download was started or cancelled, or why not. */
export type DownloadReply = { ok: true } | { ok: false; error: string };

/** Send one action for a model file; `failure` says what did not happen. */
async function askForModel(modelId: string, action: 'download' | 'cancel', failure: string): Promise<DownloadReply> {
  try {
    const res = await apiCall('POST', `${API_PATHS.models}/${modelId}/${action}`);
    if (isSuccess(res)) return { ok: true };
    return { ok: false, error: messageOf(res, failure) };
  } catch {
    return { ok: false, error: `${failure}. ${NO_ANSWER_PREVIEW_TOAST}` };
  }
}

/** Ask the server to start the download of one model file. */
export function requestModelDownload(modelId: string): Promise<DownloadReply> {
  return askForModel(modelId, 'download', 'The download could not start');
}

/** Ask the server to give up the download of one model file. */
export function requestModelCancel(modelId: string): Promise<DownloadReply> {
  return askForModel(modelId, 'cancel', 'The download could not be cancelled');
}
