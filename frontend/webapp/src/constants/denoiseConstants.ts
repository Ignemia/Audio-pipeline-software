// AI Denoise ranges, engines and strength presets. Mirrors DenoiseConstants, DenoiseParameterConfig and
// DenoisePresetCatalog (src/dsp_nodes/denoise); tests/test_config/test_denoise_gui_defaults.py compares them.
export const DENOISE_LIMIT_MIN_DB = 6;
export const DENOISE_LIMIT_MAX_DB = 60;
export const DENOISE_STABILITY_MAX_MS = 40;

export const DENOISE_ENGINES: { value: string; label: string }[] = [
  { value: 'auto', label: 'Automatic (recommended)' },
  { value: 'inworld', label: 'Inworld Voice Isolator (high-end NVIDIA)' },
  { value: 'dpdfnet8', label: 'DPDFNet-8 (best for AMD and mid-range cards)' },
  { value: 'dpdfnet2', label: 'DPDFNet-2 (lightest)' },
];

// Heavy enough to need priority on the graphics card and a warning when a game starts.
export const DENOISE_DEMANDING: string[] = ['inworld', 'dpdfnet8'];

export const DENOISE_PRESETS: { id: string; label: string; limit: number }[] = [
  { id: 'natural', label: 'Natural', limit: 12 },
  { id: 'balanced', label: 'Balanced', limit: 28 },
  { id: 'strong', label: 'Strong', limit: 42 },
  { id: 'maximum', label: 'Maximum', limit: 60 },
];

export function denoisePresetFor(limit: number): string {
  return DENOISE_PRESETS.find((preset) => Math.abs(preset.limit - limit) <= 0.5)?.id ?? 'custom';
}

export function denoiseEngineName(engine: string): string {
  const names: Record<string, string> = {
    auto: 'Automatic', inworld: 'Inworld', dpdfnet8: 'DPDFNet-8', dpdfnet2: 'DPDFNet-2',
    dpdfnet2_cpu: 'DPDFNet-2 (CPU)',
  };
  return names[engine] ?? engine;
}
