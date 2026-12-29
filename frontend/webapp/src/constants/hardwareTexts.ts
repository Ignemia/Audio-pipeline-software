// The words for the class of this computer and for the hints about it. ** marks bold words.
import type { DenoiseEngineId, DeviceKind } from '../workstation/denoiseApi.ts';
import type { HardwareTier, HardwareWarning } from '../workstation/hardwareApi.ts';
import { denoiseEngineName } from './denoiseConstants.ts';

export const TIER_NAMES: Record<HardwareTier, string> = { budget: 'Budget PC', mid: 'Mid-range PC', high: 'High-end PC' };
export const UNKNOWN_PART = 'Unknown';
const MB_PER_GB = 1024;
/** Windows keeps some memory back; memory is sold in steps of this size, small ones in finer steps. */
const MEMORY_STEP_GB = 4;
const FINE_MEMORY_STEP_GB = 2;
const FINE_MEMORY_BELOW_GB = 12;

const DEVICE_WORDS: Record<DeviceKind, string> = {
  cpu: 'processor', directml: 'graphics card', npu: 'AI processor', apple_gpu: 'graphics part',
};
/** The model to take when one is too heavy. */
const LIGHTER_MODEL: Partial<Record<DenoiseEngineId, DenoiseEngineId>> = {
  dpdfnet8: 'dpdfnet2', fastenhancer_m: 'fastenhancer_s', inworld: 'fastenhancer_m',
};

/** The memory of the computer as it is sold, such as "32 GB". */
export function memoryText(memoryMb: number): string {
  if (memoryMb <= 0) return UNKNOWN_PART;
  const sizeGb = memoryMb / MB_PER_GB;
  const step = sizeGb < FINE_MEMORY_BELOW_GB ? FINE_MEMORY_STEP_GB : MEMORY_STEP_GB;
  return `${Math.ceil(sizeGb / step) * step} GB`;
}

/** A graphics card with its memory, when it has at least 1 GB of its own. */
export function cardText(name: string, memoryMb: number): string {
  const sizeGb = Math.round(memoryMb / MB_PER_GB);
  return sizeGb > 0 ? `${name} · ${sizeGb} GB` : name;
}

/** The processor with its cores, when they are known. */
export function processorText(name: string, cores: number): string {
  if (!name) return UNKNOWN_PART;
  return cores > 0 && !/\d-Core/.test(name) ? `${name} · ${cores} cores` : name;
}

/** Whether a model fits its device, or did not run there, in a few sentences. */
export function modelWarningText({ id, model, basis, p95Ms, limitMs }: HardwareWarning, kind: DeviceKind, offered: readonly string[]): string {
  const name = `**${denoiseEngineName(model)}**`;
  if (id === 'model_failed') {
    return `${name} did not run on your ${DEVICE_WORDS[kind]}: its test at the start failed. That does not mean your PC is too slow. A newer driver or a new download of the model may help.`;
  }
  const start = basis === 'guessed' ? 'Probably: ' : '';
  const about = basis === 'measured' ? '' : 'about ';
  const time = p95Ms === null ? '' : `: it needs ${about}${p95Ms.toFixed(1)} of ${limitMs} ms`;
  if (id === 'model_too_slow') {
    return `${start}${name} is too slow for your ${DEVICE_WORDS[kind]}${time}. The app will use a lighter model or turn noise removal off.`;
  }
  const lighter = LIGHTER_MODEL[model as DenoiseEngineId];
  const advice = lighter && offered.includes(lighter) ? ` **${denoiseEngineName(lighter)}** is safer.` : '';
  return `${start}${name} is close to the limit of your ${DEVICE_WORDS[kind]}${time}. When the PC is busy, some noise may get through.${advice}`;
}

/** That the computer has little memory. */
export function lowMemoryText(memoryGb: number | null): string {
  const size = memoryGb === null ? 'little' : `only ${Math.round(memoryGb)} GB of`;
  return `Your PC has ${size} memory. Close programs you do not need while you talk.`;
}
