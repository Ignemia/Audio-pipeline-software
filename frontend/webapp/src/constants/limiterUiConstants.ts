// The ranges, defaults and keys below mirror the Python source and are changed there first:
//   src/dsp_nodes/limiter/: limiter_constants (LimiterConstants),
//     limiter_param_keys, limiter_telemetry_keys,
//     enums.py (LimiterReactionMode / LimiterPresetId)
//   src/dsp_output_controls/level_stage_constants (LevelStageConstants)
//   src/config/default_settings_factory (DefaultSettingsFactory.DEFAULT_NODE_PARAMS)
import type { LimiterReactionMode } from '../types/nodeChoices.ts';

export class LimiterUiConstants {
  // Parameter ranges (LevelStageConstants LIMITER_*)
  static MIN_CEILING_DB = -12.0;
  static MAX_CEILING_DB = 0.0;
  static MIN_RELEASE_MS = 10.0;
  static MAX_RELEASE_MS = 500.0;
  static MIN_LOOKAHEAD_MS = 0.5;
  static MAX_LOOKAHEAD_MS = 5.0;
  static MIN_HOLD_MS = 0.0;
  static MAX_HOLD_MS = 5.0;

  // Calibrated factory defaults
  static DEFAULT_CEILING_DB = -1.0;
  static DEFAULT_RELEASE_MS = 35.0;
  static DEFAULT_LOOKAHEAD_MS = 1.5;
  static DEFAULT_HOLD_MS = 0.5;
  static DEFAULT_TRUE_PEAK = true;
  static DEFAULT_AUTO_RELEASE = true;

  // LimiterReactionMode macro timing profiles (LimiterConstants FAST_*/SMOOTH_*)
  static REACTION_FAST: LimiterReactionMode = 'fast';
  static REACTION_SMOOTH: LimiterReactionMode = 'smooth';
  static FAST_RELEASE_MS = 35.0;
  static FAST_LOOKAHEAD_MS = 1.5;
  static FAST_HOLD_MS = 0.5;
  static SMOOTH_RELEASE_MS = 75.0;
  static SMOOTH_LOOKAHEAD_MS = 3.0;
  static SMOOTH_HOLD_MS = 1.0;
  /** A state without a reaction mode counts as fast up to this much above the fast release. */
  static REACTION_GUESS_MARGIN_MS = 5.0;
  /** A peak this close under the ceiling counts as limited. */
  static LIMITING_MARGIN_DB = 0.1;

  // LimiterTelemetryKeys consumed by the popup readouts
  static TELEM_GAIN_REDUCTION_DB = 'gain_reduction_db';
  static TELEM_IS_LIMITING = 'is_limiting';
  static TELEM_INPUT_TRUE_PEAK_DBTP = 'input_true_peak_dbtp';
  static TELEM_OUTPUT_TRUE_PEAK_DBTP = 'output_true_peak_dbtp';
  static TELEM_HEADROOM_DB = 'headroom_db';

  // Scream-Guard meter lane scale (shared by the live bar and the ceiling marker
  // so the marker sits at the same dBFS position the bar is clipped to).
  static METER_MIN_DB = -24.0;
  static METER_MAX_DB = 0.0;
  static METER_MIN_PCT = 2.0;
  static METER_MAX_PCT = 99.0;
}

/** The times a reaction mode stands for. */
export function reactionTiming(mode: LimiterReactionMode): { release: number; lookahead: number; holdMs: number } {
  if (mode === LimiterUiConstants.REACTION_SMOOTH) {
    return {
      release: LimiterUiConstants.SMOOTH_RELEASE_MS,
      lookahead: LimiterUiConstants.SMOOTH_LOOKAHEAD_MS,
      holdMs: LimiterUiConstants.SMOOTH_HOLD_MS
    };
  }
  return {
    release: LimiterUiConstants.FAST_RELEASE_MS,
    lookahead: LimiterUiConstants.FAST_LOOKAHEAD_MS,
    holdMs: LimiterUiConstants.FAST_HOLD_MS
  };
}
