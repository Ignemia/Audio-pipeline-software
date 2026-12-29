// Silero model status + explicit download (plan 13-001d) and the VAD hook client count (13-003 O3).
import { computed, reactive } from 'vue';
import { fetchModelFile, requestModelCancel, requestModelDownload, type DownloadReply, type ModelFileStatus } from './modelsApi';
import { requestHookClientCount } from './speechGateModelApi';

const SILERO_MODEL_ID = 'silero';

export const speechGateModel = reactive({
  status: { state: 'idle', present: false, sha256Ok: false, sizeBytes: 0, downloadBytes: 0, error: '', loaded: false } as ModelFileStatus,
  known: false,
  offline: false,
  hookClients: 0,
  hookKnown: false,
  message: '',
});

/** The Silero model has to be downloaded first. */
export const isModelMissing = computed(() => speechGateModel.known && !(speechGateModel.status.present && speechGateModel.status.sha256Ok));

/** Read whether the speech model file is there. */
export async function refreshModelStatus(): Promise<boolean> {
  const status = await fetchModelFile(SILERO_MODEL_ID);
  speechGateModel.offline = !status;
  if (!status) return false;
  speechGateModel.status = status;
  speechGateModel.known = true;
  return true;
}

/** Keep why a wish about the download was refused, and read the new state. */
async function takeReply(reply: DownloadReply): Promise<boolean> {
  speechGateModel.message = reply.ok ? '' : reply.error;
  await refreshModelStatus();
  return reply.ok;
}

/** Ask the app to fetch the speech model; false when it cannot start. */
export async function startModelDownload(): Promise<boolean> {
  return takeReply(await requestModelDownload(SILERO_MODEL_ID));
}

/** Give up the download of the speech model; false when none runs. */
export async function cancelModelDownload(): Promise<boolean> {
  return takeReply(await requestModelCancel(SILERO_MODEL_ID));
}

/** Read the programs that follow the push-to-talk signal. */
export async function refreshHookClients(): Promise<boolean> {
  const clients = await requestHookClientCount();
  if (clients === null) return false;
  speechGateModel.hookClients = clients;
  speechGateModel.hookKnown = true;
  return true;
}
