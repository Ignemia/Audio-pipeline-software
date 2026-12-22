// AI Denoise status and explicit model downloads. A download only ever starts from a button.
import { reactive } from 'vue';
import { apiCall, dataOf, isSuccess, messageOf } from './wsHttp';

export const DENOISE_STATUS_URL = '/api/denoise/status';
export const MODELS_URL = '/api/models';
export const DENOISE_POLL_MS = 2000;

export interface DenoiseModel {
  id: string;
  title: string;
  license: string;
  download_bytes: number;
  installed: boolean;
  state: string;
  error: string;
}

// One thing in this computer that can run a model, with the models it may run (the preselected one first).
export interface DenoiseDevice {
  key: string;
  kind: string;
  name: string;
  memory_mb: number;
  used_by_games: boolean;
  untried: boolean;
  models: string[];
}

export interface DenoiseStatus {
  devices: DenoiseDevice[];
  recommended_device: string;
  npu: { present: boolean; installed: boolean; install_command: string };
  models: DenoiseModel[];
  inworld: { installed: boolean; usable: boolean; reason: string; version: string; install_command: string };
  node: { health: string; message: string; engine: string; device: string; device_name: string; on_game_card: boolean; asleep: boolean; speech_gate_first: boolean; infer_ms: number; late_percent: number; latency_ms: number; reduction_db: number; gpu_priority: boolean; gpu_priority_message: string; restart_required: boolean };
}

export const denoiseStore = reactive({
  status: null as DenoiseStatus | null,
  message: '',
});

const text = (value: unknown): string => (typeof value === 'string' ? value : '');
const num = (value: unknown): number => (typeof value === 'number' && Number.isFinite(value) ? value : 0);
const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === 'object' ? (value as Record<string, unknown>) : {};
const list = (value: unknown): Record<string, unknown>[] => (Array.isArray(value) ? value.map(record) : []);

function parseStatus(data: Record<string, unknown>): DenoiseStatus {
  const npu = record(data.npu);
  const inworld = record(data.inworld);
  const node = record(data.node);
  return {
    devices: list(data.devices).map((item) => ({
      key: text(item.key), kind: text(item.kind), name: text(item.name), memory_mb: num(item.memory_mb),
      used_by_games: Boolean(item.used_by_games), untried: Boolean(item.untried),
      models: Array.isArray(item.models) ? item.models.map(text) : [],
    })),
    recommended_device: text(data.recommended_device),
    npu: { present: Boolean(npu.present), installed: Boolean(npu.installed), install_command: text(npu.install_command) },
    models: list(data.models).map((item) => ({
      id: text(item.id), title: text(item.title), license: text(item.license),
      download_bytes: num(item.download_bytes), installed: Boolean(item.installed),
      state: text(item.state) || 'idle', error: text(item.error),
    })),
    inworld: {
      installed: Boolean(inworld.installed), usable: Boolean(inworld.usable), reason: text(inworld.reason),
      version: text(inworld.version), install_command: text(inworld.install_command),
    },
    node: {
      health: text(node.health), message: text(node.message), engine: text(node.engine),
      device: text(node.device), device_name: text(node.device_name), on_game_card: Boolean(node.on_game_card),
      asleep: Boolean(node.asleep), speech_gate_first: Boolean(node.speech_gate_first),
      infer_ms: num(node.infer_ms), late_percent: num(node.late_percent),
      latency_ms: num(node.latency_ms), reduction_db: num(node.reduction_db),
      gpu_priority: Boolean(node.gpu_priority), gpu_priority_message: text(node.gpu_priority_message),
      restart_required: Boolean(node.restart_required),
    },
  };
}

async function withDownloadState(status: DenoiseStatus): Promise<DenoiseStatus> {
  for (const model of status.models) {
    const res = await apiCall('GET', `${MODELS_URL}/${model.id}`);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (data) {
      model.state = text(data.state) || model.state;
      model.error = text(data.error);
    }
  }
  return status;
}

export async function fetchDenoiseStatus(): Promise<boolean> {
  try {
    const res = await apiCall('GET', DENOISE_STATUS_URL);
    const data = isSuccess(res) ? dataOf(res) : null;
    if (!data) return false;
    denoiseStore.status = await withDownloadState(parseStatus(data));
    return true;
  } catch {
    return false;
  }
}

export async function startDenoiseDownload(modelId: string): Promise<boolean> {
  try {
    const res = await apiCall('POST', `${MODELS_URL}/${modelId}/download`);
    denoiseStore.message = isSuccess(res) ? '' : messageOf(res, 'The download could not start');
    await fetchDenoiseStatus();
    return isSuccess(res);
  } catch {
    denoiseStore.message = 'The download could not start (server unreachable)';
    return false;
  }
}
