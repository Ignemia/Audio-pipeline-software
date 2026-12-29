// AI Denoise ranges, engines and strength presets. Mirrors DenoiseConstants, DenoiseParameterConfig and
// DenoisePresetCatalog (src/dsp_nodes/denoise); tests/test_config/test_denoise_gui_defaults.py compares them.
import type { DenoiseEngineId, DenoiseHealth } from '../types/denoise.ts';

export const DENOISE_LIMIT_MIN_DB = 6;
export const DENOISE_LIMIT_MAX_DB = 60;
export const DENOISE_STABILITY_MAX_MS = 40;
/** A strength this close to that of a preset counts as the preset. */
export const DENOISE_PRESET_MATCH_TOLERANCE_DB = 0.5;

/** What the page knows about one noise removal model. */
export interface DenoiseModelTraits {
  /** The line in the model list. */
  label: string;
  /** The name in running text. */
  name: string;
  /** Heavy enough to need priority on the graphics card and a warning when a game starts. */
  isDemanding: boolean;
  runsOnCpu: boolean;
}

// The order is the order of the list.
export const DENOISE_MODELS: Record<DenoiseEngineId, DenoiseModelTraits> = {
  auto: { label: 'Automatic (recommended)', name: 'Automatic', isDemanding: false, runsOnCpu: false },
  inworld: { label: 'Inworld Voice Isolator (best quality, heavy)', name: 'Inworld', isDemanding: true, runsOnCpu: false },
  dpdfnet8: { label: 'DPDFNet-8 (best on the processor)', name: 'DPDFNet-8', isDemanding: false, runsOnCpu: true },
  dpdfnet2: { label: 'DPDFNet-2 (for slower computers)', name: 'DPDFNet-2', isDemanding: false, runsOnCpu: true },
  fastenhancer_s: {
    label: 'FastEnhancer-S (lightest on a graphics card)', name: 'FastEnhancer-S', isDemanding: false, runsOnCpu: false,
  },
  fastenhancer_m: { label: 'FastEnhancer-M (cleaner, still light)', name: 'FastEnhancer-M', isDemanding: true, runsOnCpu: false },
};

const MODEL_IDS = Object.keys(DENOISE_MODELS) as DenoiseEngineId[];

export const DENOISE_ENGINES = MODEL_IDS.map((value) => ({ value, label: DENOISE_MODELS[value].label }));
export const DENOISE_DEMANDING: string[] = MODEL_IDS.filter((id) => DENOISE_MODELS[id].isDemanding);
export const DENOISE_PROCESSOR_MODELS: string[] = MODEL_IDS.filter((id) => DENOISE_MODELS[id].runsOnCpu);

/** The states in which no noise is removed although it should be. */
export const DENOISE_TROUBLED: readonly DenoiseHealth[] = ['dry', 'missing_model', 'fault'];

export const DENOISE_PRESETS = [
  { id: 'natural', label: 'Natural', limit: 12 },
  { id: 'balanced', label: 'Balanced', limit: 28 },
  { id: 'strong', label: 'Strong', limit: 42 },
  { id: 'maximum', label: 'Maximum', limit: 60 },
] as const;

/** A strength preset; 'custom' stands for any other strength. */
export type DenoisePresetId = (typeof DENOISE_PRESETS)[number]['id'];

// Shown until the node has reported its own model; equal to the backend's choice.
export const DENOISE_FALLBACK_ENGINE = 'dpdfnet8';

/** The parameter values a preset sets. */
export function denoisePresetValues(id: DenoisePresetId): { limit: number; preset: DenoisePresetId } {
  // Every id of the type is a row of the list.
  return { limit: DENOISE_PRESETS.find((preset) => preset.id === id)!.limit, preset: id };
}

/** The preset with this strength, or 'custom'. */
export function denoisePresetFor(limit: number): DenoisePresetId | 'custom' {
  return DENOISE_PRESETS.find((preset) => Math.abs(preset.limit - limit) <= DENOISE_PRESET_MATCH_TOLERANCE_DB)?.id ?? 'custom';
}

/** The words for a noise removal strength in dB. */
export function denoiseStrengthText(limit: unknown): string {
  return Number(limit) >= DENOISE_LIMIT_MAX_DB ? 'Full' : `${limit} dB`;
}

/** The display name of an engine id; an id the page does not know shows as it is. */
export function denoiseEngineName(engine: string): string {
  return DENOISE_MODELS[engine as DenoiseEngineId]?.name ?? engine;
}
