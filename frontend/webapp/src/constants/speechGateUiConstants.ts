// The linear sliders of the speech gate dialog; the logarithmic ones are in
// workstation/speechGateParams. SpeechGateConstants of src/dsp_nodes/speech_gate is the source.
import type { SliderRange } from './sliderRange.ts';

export class SpeechGateUiConstants {
  /** An open level check stays open this far below the Minimum Voice Level. */
  static readonly LEVEL_HYSTERESIS_DB = 6;

  static readonly SENSITIVITY_SLIDER: SliderRange = { min: 0, max: 100, step: 1 };
  static readonly MIN_LEVEL_SLIDER: SliderRange = { min: -80, max: -10, step: 1 };
  static readonly BASIC_CLOSE_DELAY_SLIDER: SliderRange = { min: 100, max: 1500, step: 10 };
  static readonly HANGOVER_SLIDER: SliderRange = { min: 0, max: 1500, step: 10 };
  static readonly ON_THRESH_SLIDER: SliderRange = { min: 0.06, max: 0.95, step: 0.01 };
  static readonly OFF_THRESH_SLIDER: SliderRange = { min: 0.01, max: 0.9, step: 0.01 };
  /** Both probability sliders have these ends, so that their knobs can be compared. */
  static readonly PROBABILITY_SCALE: SliderRange = {
    min: SpeechGateUiConstants.OFF_THRESH_SLIDER.min, max: SpeechGateUiConstants.ON_THRESH_SLIDER.max, step: 0.01,
  };
  static readonly SMOOTH_SLIDER: SliderRange = { min: 0, max: 100, step: 1 };
  static readonly MIN_HOLD_SLIDER: SliderRange = { min: 0, max: 1000, step: 10 };
  static readonly ATTACK_SLIDER: SliderRange = { min: 1, max: 20, step: 0.5 };
  static readonly RELEASE_SLIDER: SliderRange = { min: 5, max: 300, step: 5 };
  static readonly FLOOR_SLIDER: SliderRange = { min: -120, max: 0, step: 1 };
}
