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

export const DENOISE_PRESETS: { id: string; label: string; limit: number }[] = [
  { id: 'natural', label: 'Natural', limit: 12 },
  { id: 'balanced', label: 'Balanced', limit: 28 },
  { id: 'strong', label: 'Strong', limit: 42 },
  { id: 'maximum', label: 'Maximum', limit: 60 },
];

// Shown until the node has reported its own values; equal to the backend defaults.
export const DENOISE_DEFAULT_LIMIT_DB = 28;
export const DENOISE_FALLBACK_ENGINE = 'dpdfnet8';

/** The parameter values a preset sets. */
export function denoisePresetValues(id: string): { limit: number; preset: string } {
  const limit = DENOISE_PRESETS.find((preset) => preset.id === id)?.limit ?? DENOISE_DEFAULT_LIMIT_DB;
  return { limit, preset: id };
}

/** The preset with this strength, or 'custom'. */
export function denoisePresetFor(limit: number): string {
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
