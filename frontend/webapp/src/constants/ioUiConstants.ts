// The sliders of the input and the output dialog. IoNodeConstants of src/dsp_nodes/io_common and
// LevelStageConstants of src/dsp_output_controls are the source.
import type { SliderRange } from './sliderRange.ts';

export class IoUiConstants {
  /** The DC blocker of the microphone removes what lies below this. */
  static readonly DC_CUTOFF_HZ = 5;
  static readonly GAIN_SLIDER: SliderRange = { min: -24, max: 24, step: 0.5 };
  static readonly SMOOTH_SLIDER: SliderRange = { min: 0, max: 30, step: 0.5 };
  static readonly CAP_SLIDER: SliderRange = { min: -36, max: 0, step: 0.5 };
}
