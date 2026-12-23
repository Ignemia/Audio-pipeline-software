// Which models a device may run, as the server reports it, and the names shown in the AI Denoise popup.
import type { DenoiseDevice, DenoiseStatus } from '../../workstation/denoiseApi';

const PROCESSOR_MODELS: string[] = ['dpdfnet8', 'dpdfnet2'];

export function deviceLabel(device: DenoiseDevice): string {
  const kind = device.kind === 'cpu' ? '' : device.kind === 'npu' ? 'AI processor (NPU): ' : 'Graphics card: ';
  const notes = [device.used_by_games ? 'used by your games' : '', device.untried ? 'not tried yet' : ''].filter(Boolean);
  return `${kind}${device.name}${notes.length ? ` (${notes.join(', ')})` : ''}`;
}

// A saved device that is not in this computer. "gpu" comes from the settings of an older version.
export function missingDeviceLabel(key: string): string {
  return key === 'gpu' ? 'The strongest graphics card' : 'A device that is not connected';
}

export function findDevice(status: DenoiseStatus | null, key: string): DenoiseDevice | null {
  const devices = status?.devices ?? [];
  if (key === 'gpu') return devices.filter((item) => item.kind === 'directml').sort((a, b) => b.memory_mb - a.memory_mb)[0] ?? null;
  return devices.find((item) => item.key === key) ?? null;
}

// Automatic is the processor; on a Mac it is the graphics part once Inworld is installed.
export function modelsFor(status: DenoiseStatus | null, key: string): string[] {
  if (key !== 'auto') return findDevice(status, key)?.models ?? PROCESSOR_MODELS;
  const apple = findDevice(status, 'apple');
  return apple && status?.inworld.installed ? apple.models : findDevice(status, 'cpu')?.models ?? PROCESSOR_MODELS;
}

export function isInstalled(status: DenoiseStatus | null, model: string): boolean {
  if (!status) return true;
  if (model === 'inworld') return status.inworld.installed;
  return Boolean(status.models.find((item) => item.id === model)?.installed);
}
