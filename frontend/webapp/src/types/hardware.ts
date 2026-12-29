// What the app says about the class of this computer: the words it uses and its hints.

/** How much a computer can do; mirrors HardwareTier of the app. */
export const HARDWARE_TIERS = ['budget', 'mid', 'high'] as const;
export type HardwareTier = (typeof HARDWARE_TIERS)[number];
/** Mirrors ReportState of the app. */
export type HardwareState = 'checking' | 'ready' | 'failed';
/** Where a number comes from; mirrors FigureBasis of the app. */
export type FigureBasis = 'measured' | 'guessed' | 'none';

/** Mirrors HardwareWarningId of the app. */
export type HardwareWarningId = 'model_failed' | 'model_too_slow' | 'model_tight' | 'low_ram';

/** One hint of the app; the page has the words for its id. */
export interface HardwareWarning {
  id: HardwareWarningId;
  model: string;
  /** Key of the device, as in the status of AI Denoise. */
  device: string;
  basis: FigureBasis;
  /** Time per piece of sound; null when it is not known. */
  p95Ms: number | null;
  /** The time a model may take for it; null when the warning is not about a model. */
  limitMs: number | null;
  memoryGb: number | null;
}
