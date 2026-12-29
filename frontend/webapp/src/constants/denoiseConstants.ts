// AI Denoise ranges, engines and strength presets. Mirrors DenoiseConstants, DenoiseParameterConfig and
// DenoisePresetCatalog (src/dsp_nodes/denoise); tests/test_config/test_denoise_gui_defaults.py compares them.
export const DENOISE_LIMIT_MIN_DB = 6;
export const DENOISE_LIMIT_MAX_DB = 60;
export const DENOISE_STABILITY_MAX_MS = 40;

export const DENOISE_ENGINES: { value: string; label: string }[] = [
  { value: 'auto', label: 'Automatic (recommended)' },
  { value: 'inworld', label: 'Inworld Voice Isolator (best quality, heavy)' },
  { value: 'dpdfnet8', label: 'DPDFNet-8 (best on the processor)' },
  { value: 'dpdfnet2', label: 'DPDFNet-2 (for slower computers)' },
  { value: 'fastenhancer_s', label: 'FastEnhancer-S (lightest on a graphics card)' },
  { value: 'fastenhancer_m', label: 'FastEnhancer-M (cleaner, still light)' },
];

// Heavy enough to need priority on the graphics card and a warning when a game starts.
export const DENOISE_DEMANDING: string[] = ['inworld', 'fastenhancer_m'];

export const DENOISE_PRESETS = [
  { id: 'natural', label: 'Natural', limit: 12 },
  { id: 'balanced', label: 'Balanced', limit: 28 },
  { id: 'strong', label: 'Strong', limit: 42 },
  { id: 'maximum', label: 'Maximum', limit: 60 },
] as const;

/** A strength preset; 'custom' stands for any other strength. */
export type DenoisePresetId = (typeof DENOISE_PRESETS)[number]['id'];

// Shown until the node has reported its own values; equal to the backend defaults.
export const DENOISE_DEFAULT_LIMIT_DB = 28;
export const DENOISE_FALLBACK_ENGINE = 'dpdfnet8';

/** The parameter values a preset sets. */
export function denoisePresetValues(id: DenoisePresetId): { limit: number; preset: DenoisePresetId } {
  // Every id of the type is a row of the list.
  return { limit: DENOISE_PRESETS.find((preset) => preset.id === id)!.limit, preset: id };
}

/** The preset with this strength, or 'custom'. */
export function denoisePresetFor(limit: number): DenoisePresetId | 'custom' {
  return DENOISE_PRESETS.find((preset) => Math.abs(preset.limit - limit) <= 0.5)?.id ?? 'custom';
}

/** The words for a noise removal strength in dB. */
export function denoiseStrengthText(limit: unknown): string {
  return Number(limit) >= DENOISE_LIMIT_MAX_DB ? 'Full' : `${limit} dB`;
}

/** The display name of an engine id. */
export function denoiseEngineName(engine: string): string {
  const names: Record<string, string> = {
    auto: 'Automatic', inworld: 'Inworld', dpdfnet8: 'DPDFNet-8', dpdfnet2: 'DPDFNet-2',
    fastenhancer_s: 'FastEnhancer-S', fastenhancer_m: 'FastEnhancer-M',
  };
  return names[engine] ?? engine;
}
