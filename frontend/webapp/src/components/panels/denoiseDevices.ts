// Which models a device may run, as the server reports it, and the names shown in the AI Denoise popup.
import { DENOISE_PROCESSOR_MODELS } from '../../constants/denoiseConstants';
import { unreadText, type ReadOutcome } from '../../workstation/deviceOptions';
import type { InferenceDeviceKey } from '../../types/denoise';
import type { DenoiseDevice, DenoiseStatus } from '../../workstation/denoiseApi';

const ANY_CARD: InferenceDeviceKey = 'gpu';

/** Words in front of a device name; the processor needs none. */
function kindPrefix(kind: DenoiseDevice['kind']): string {
  if (kind === 'cpu') return '';
  return kind === 'npu' ? 'AI processor (NPU): ' : 'Graphics card: ';
}

/** The device's line in the device list: what it is, its name and its caveats. */
export function deviceLabel(device: DenoiseDevice): string {
  const kind = kindPrefix(device.kind);
  const notes = [device.used_by_games ? 'used by your games' : '', device.untried ? 'not tried yet' : ''].filter(Boolean);
  return `${kind}${device.name}${notes.length ? ` (${notes.join(', ')})` : ''}`;
}

/**
 * A saved device that is not in the list, which says nothing before it was read. "gpu" comes from the
 * settings of an older version.
 */
export function missingDeviceLabel(key: string, read: ReadOutcome): string {
  if (key === ANY_CARD) return 'The strongest graphics card';
  return unreadText(read) || 'A device that is not connected';
}

/**
 * The device noise removal runs on with this saved choice; null while the status is unknown. Which
 * device "auto" and the old "gpu" stand for, the app says.
 */
export function findDevice(status: DenoiseStatus | null, key: string): DenoiseDevice | null {
  const wanted = status?.resolved_devices?.[key] ?? key;
  return status?.devices.find((item) => item.key === wanted) ?? null;
}

/** The models a device offers. */
export function modelsFor(status: DenoiseStatus | null, key: string): string[] {
  return findDevice(status, key)?.models ?? DENOISE_PROCESSOR_MODELS;
}

/** The model that runs with this choice; empty while Automatic has not reported one for the device. */
export function engineInUse(status: DenoiseStatus | null, device: string, model: string): string {
  if (model !== 'auto') return model;
  const node = status?.node;
  return node?.engine && (device === 'auto' || findDevice(status, device)?.key === node.device) ? node.engine : '';
}

/** True when the model can run without a download or install; also true while the status is unknown. */
export function isInstalled(status: DenoiseStatus | null, model: string): boolean {
  if (!status) return true;
  if (model === 'inworld') return status.inworld.installed;
  return Boolean(status.models.find((item) => item.id === model)?.installed);
}

/** True while the AI processor is chosen or suggested and still needs its extra download. */
export function needsNpuInstall(status: DenoiseStatus | null, device: string): boolean {
  if (!status?.npu.present || status.npu.installed) return false;
  return device === 'npu' || (device === 'auto' && findDevice(status, status.recommended_device)?.kind === 'npu');
}
