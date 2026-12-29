// AI Denoise: its devices, models and state.
import { reactive } from 'vue';
import { list, num, record, text } from './apiValues';
import { downloadStateOf, fetchModelFiles, requestModelDownload, type DownloadState } from './modelsApi';
import { apiCall, dataOf, isSuccess } from './wsHttp';

export const DENOISE_STATUS_URL = '/api/denoise/status';

// The types below mirror the Python enums InferenceDevice, InferenceDeviceKey, DenoiseEngineId,
// DenoiseHealth, DenoiseFailPolicy and DenoiseGpuPriority.

/** Kind of hardware a model runs on. */
export type DeviceKind = 'cpu' | 'directml' | 'npu' | 'apple_gpu';
/** The device the user picks for noise removal. */
export type InferenceDeviceKey = 'auto' | 'cpu' | 'gpu' | 'npu' | 'apple';
/** A noise removal model, or the app's own choice. */
export type DenoiseEngineId = 'auto' | 'inworld' | 'dpdfnet8' | 'dpdfnet2' | 'fastenhancer_s' | 'fastenhancer_m';
/** What noise removal does now. */
export type DenoiseHealth = 'not_built' | 'off' | 'warming_up' | 'running' | 'dry' | 'missing_model' | 'fault';
/** What is sent on when noise removal fails. */
export type DenoiseFailPolicy = 'dry' | 'mute';
/** Whether noise removal gets priority on the graphics card. */
export type DenoiseGpuPriority = 'auto' | 'on' | 'off';

/** One noise removal model on offer. */
export interface DenoiseModel {
  id: string;
  title: string;
  license: string;
  download_bytes: number;
  installed: boolean;
  state: DownloadState;
  error: string;
}

/**
 * One thing in this computer that can run a model, with the models it may run (the preselected one
 * first).
 */
export interface DenoiseDevice {
  key: string;
  kind: DeviceKind;
  name: string;
  memory_mb: number;
  used_by_games: boolean;
  untried: boolean;
  models: string[];
}

/** What the noise removal of the app is doing now. */
export interface DenoiseNodeStatus {
  health: DenoiseHealth | '';
  message: string;
  engine: DenoiseEngineId | '';
  device: string;
  device_name: string;
  on_game_card: boolean;
  asleep: boolean;
  speech_gate_first: boolean;
  infer_ms: number;
  late_percent: number;
  latency_ms: number;
  reduction_db: number;
  gpu_priority_message: string;
  restart_required: boolean;
  restart_problem: string;
}

/** What the app reports about noise removal. */
export interface DenoiseStatus {
  devices: DenoiseDevice[];
  recommended_device: string;
  npu: { present: boolean; installed: boolean; install_command: string };
  models: DenoiseModel[];
  inworld: { installed: boolean; reason: string; version: string; install_command: string };
  node: DenoiseNodeStatus;
}

export const denoiseStore = reactive({
  status: null as DenoiseStatus | null,
  message: '',
  offline: false,
});

let downloadChanges = 0; // counts downloads when asked for and when answered, so that older reads are dropped

/** Turn the server answer into a status, with safe values for anything missing. */
function parseStatus(data: Record<string, unknown>): DenoiseStatus {
  const npu = record(data.npu);
  const inworld = record(data.inworld);
  const node = record(data.node);
  return {
    devices: list(data.devices).map((item) => ({
      key: text(item.key), kind: text(item.kind) as DeviceKind, name: text(item.name), memory_mb: num(item.memory_mb),
      used_by_games: Boolean(item.used_by_games), untried: Boolean(item.untried),
      models: Array.isArray(item.models) ? item.models.map((id) => text(id)) : [],
    })),
    recommended_device: text(data.recommended_device),
    npu: { present: Boolean(npu.present), installed: Boolean(npu.installed), install_command: text(npu.install_command) },
    models: list(data.models).map((item) => ({
      id: text(item.id), title: text(item.title), license: text(item.license),
      download_bytes: num(item.download_bytes), installed: Boolean(item.installed),
      state: downloadStateOf(item.state), error: text(item.error),
    })),
    inworld: {
      installed: Boolean(inworld.installed), reason: text(inworld.reason),
      version: text(inworld.version), install_command: text(inworld.install_command),
    },
    node: {
      health: text(node.health) as DenoiseHealth | '', message: text(node.message),
      engine: text(node.engine) as DenoiseEngineId | '',
      device: text(node.device), device_name: text(node.device_name), on_game_card: Boolean(node.on_game_card),
      asleep: Boolean(node.asleep), speech_gate_first: Boolean(node.speech_gate_first),
      infer_ms: num(node.infer_ms), late_percent: num(node.late_percent),
      latency_ms: num(node.latency_ms), reduction_db: num(node.reduction_db),
      gpu_priority_message: text(node.gpu_priority_message),
      restart_required: Boolean(node.restart_required),
      restart_problem: text(node.restart_problem),
    },
  };
}

/** Add each model file's download state to the status. */
async function withDownloadState(status: DenoiseStatus): Promise<DenoiseStatus> {
  const files = await fetchModelFiles();
  for (const model of status.models) {
    const file = files.get(model.id);
    if (file) {
      model.state = file.state;
      model.error = file.error;
    }
  }
  return status;
}

/** Read the status into the store; false when the server does not answer. */
export async function fetchDenoiseStatus(): Promise<boolean> {
  const sentAt = downloadChanges;
  try {
    const res = await apiCall('GET', DENOISE_STATUS_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    denoiseStore.offline = !data;
    if (!data) return false;
    const status = await withDownloadState(parseStatus(data));
    if (sentAt === downloadChanges) denoiseStore.status = status;
    return true;
  } catch {
    denoiseStore.offline = true;
    return false;
  }
}

/** Start a model download and keep what went wrong in the store. */
export async function startDenoiseDownload(modelId: string): Promise<boolean> {
  downloadChanges += 1;
  denoiseStore.message = await requestModelDownload(modelId);
  downloadChanges += 1;
  await fetchDenoiseStatus();
  return denoiseStore.message === '';
}
