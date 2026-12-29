// What the noise removal panel and card show, and the download the panel starts.
import { reactive } from 'vue';
import { requestDenoiseStatus, type DenoiseStatus } from './denoiseApi';
import { requestModelCancel, requestModelDownload, type DownloadReply } from './modelsApi';

export const denoiseStore = reactive({
  status: null as DenoiseStatus | null,
  message: '',
  offline: false,
});

let downloadChanges = 0; // counts downloads when asked for and when answered, so that older reads are dropped

/** Read the status into the store; false when the server does not answer. */
export async function refreshDenoiseStatus(): Promise<boolean> {
  const sentAt = downloadChanges;
  try {
    const status = await requestDenoiseStatus();
    denoiseStore.offline = !status;
    if (!status) return false;
    if (sentAt === downloadChanges) denoiseStore.status = status;
    return true;
  } catch {
    denoiseStore.offline = true;
    return false;
  }
}

/** Send a wish about a model download, keep what went wrong in the store and read the new state. */
async function changeDownload(send: () => Promise<DownloadReply>): Promise<boolean> {
  downloadChanges += 1;
  const reply = await send();
  denoiseStore.message = reply.ok ? '' : reply.error;
  downloadChanges += 1;
  await refreshDenoiseStatus();
  return reply.ok;
}

/** Start the download of a model. */
export function startDenoiseDownload(modelId: string): Promise<boolean> {
  return changeDownload(() => requestModelDownload(modelId));
}

/** Give up the download of a model. */
export function cancelDenoiseDownload(modelId: string): Promise<boolean> {
  return changeDownload(() => requestModelCancel(modelId));
}
