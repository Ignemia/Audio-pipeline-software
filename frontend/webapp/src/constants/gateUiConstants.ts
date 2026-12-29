// The ranges, defaults and keys below mirror the Python source and are changed there first:
//   src/dsp_nodes/gate/gate_constants (GateConstants)
import type { DetectMode } from '../types/nodeChoices.ts';
import type { SliderRange } from './sliderRange.ts';

/** Mirrors CalibrationOutcome in src/dsp_nodes/gate/enums.py. */
export const CALIBRATION_RUNNING = 'RUNNING';
export const CALIBRATION_DONE = 'DONE';
/** Why a room calibration brought no levels, by its outcome. */
export const CALIBRATION_FAILURES: Record<string, string> = {
  CANCELLED: 'The gate was switched off or set up anew meanwhile.',
  SILENT: 'The microphone gave no sound. Check that it is not muted.',
  UNSTEADY: 'The sound changed as much as speech does. Stay quiet and try again.',
};
export const CALIBRATION_UNFINISHED = 'The app did not finish the measurement.';

/** Noise gate: detector modes, room calibration and the close level of the Basic view. */
export class GateUiConstants {
  // LevelDetectMode members
  static DETECT_MODE_RMS: DetectMode = 'RMS';
  static DETECT_MODE_PEAK: DetectMode = 'Peak';
  /** How long the app listens to the room for a calibration. */
  static CALIBRATION_SEC = 1.5;
  /** The page asks this often, this far apart, for the result of a calibration whose time is over. */
  static CALIBRATION_POLLS = 20;
  static CALIBRATION_POLL_MS = 150;
  static MIN_THRESH_DB = -80;
  /** Basic view: the gate closes this far below where it opens. */
  static BASIC_HYSTERESIS_DB = 6;
  /** Basic view: the look-ahead choices; 0 = Off. */
  static readonly BASIC_LOOKAHEAD_CHOICES_MS: readonly number[] = [0, 5, 10, 20, 40];

  // The sliders of the dialog.
  static readonly BASIC_THRESH_SLIDER: SliderRange = { min: -54, max: -30, step: 1 };
  static readonly THRESH_SLIDER: SliderRange = { min: -80, max: 0, step: 0.5 };
  static readonly FLOOR_SLIDER: SliderRange = { min: -96, max: 0, step: 1 };
  static readonly ATTACK_SLIDER: SliderRange = { min: 0.5, max: 50, step: 0.5 };
  static readonly LOOKAHEAD_SLIDER: SliderRange = { min: 0, max: 50, step: 0.5 };
  static readonly HOLD_SLIDER: SliderRange = { min: 0, max: 500, step: 5 };
  static readonly RELEASE_SLIDER: SliderRange = { min: 10, max: 1000, step: 5 };
  static readonly RMS_WINDOW_SLIDER: SliderRange = { min: 2, max: 50, step: 0.5 };
  static readonly SIDECHAIN_HPF_SLIDER: SliderRange = { min: 20, max: 500, step: 10 };
  static readonly SIDECHAIN_LPF_SLIDER: SliderRange = { min: 1500, max: 20000, step: 100 };
}
