import { APP_SAMPLE_RATE } from './audioConstants.ts';
import type { SliderRange } from './sliderRange.ts';

/** Numbers of the reference microphone and noise cancelling cards. */
export class AncUiConstants {
  /** Sound travels this far in one millisecond. */
  static SOUND_CM_PER_MS = 34.3;
  static SAMPLES_PER_MS = APP_SAMPLE_RATE / 1000;
  /** The longest delay compensation the sliders offer. */
  static MAX_DELAY_COMP_MS = 15;
  /** "Phase Match" is not measured: the card works it out from the strength setting alone. */
  static PHASE_MATCH_PCT_PER_STRENGTH = 0.95;
  static PHASE_MATCH_BASE_PCT = 4;

  // The sliders of the dialog.
  static readonly TRIM_SLIDER: SliderRange = { min: -24, max: 18, step: 0.5 };
  static readonly DELAY_COMP_SLIDER: SliderRange = { min: 0, max: AncUiConstants.MAX_DELAY_COMP_MS, step: 0.1 };
  static readonly DELAY_SAMPLES_SLIDER: SliderRange = { min: 0, max: AncUiConstants.MAX_DELAY_COMP_MS * AncUiConstants.SAMPLES_PER_MS, step: 1 };
  static readonly STRENGTH_SLIDER: SliderRange = { min: 20, max: 100, step: 1 };
  static readonly PHASE_ALIGN_SLIDER: SliderRange = { min: -3, max: 3, step: 0.1 };
  static readonly LEAK_PROTECT_SLIDER: SliderRange = { min: 10, max: 90, step: 5 };
  static readonly MU_STEP_SLIDER: SliderRange = { min: 0.005, max: 0.05, step: 0.002 };
  static readonly ALPHA_SLIDER: SliderRange = { min: 1.0, max: 2.5, step: 0.05 };
}
