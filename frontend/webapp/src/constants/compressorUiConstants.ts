// The ranges, defaults and keys below mirror the Python source and are changed there first:
//   src/dsp_nodes/compressor/: compressor_constants (CompressorConstants),
//     compressor_param_keys, compressor_telemetry_keys,
//     enums.py (CompressorPresetId); src/dsp_math/enums.py (LevelDetectMode)
//   src/config/default_settings_factory (DefaultSettingsFactory.DEFAULT_NODE_PARAMS)
import type { DetectMode } from '../types/nodeChoices.ts';

export class CompressorUiConstants {
  // Parameter ranges (CompressorConstants MIN_*/MAX_*)
  static MIN_THRESH_DB = -60.0;
  static MAX_THRESH_DB = 0.0;
  static MIN_RATIO = 1.0;
  static MAX_RATIO = 20.0;
  static MIN_KNEE_DB = 0.0;
  static MAX_KNEE_DB = 20.0;
  static MIN_ATTACK_MS = 0.5;
  static MAX_ATTACK_MS = 100.0;
  static MIN_RELEASE_MS = 10.0;
  static MAX_RELEASE_MS = 1000.0;
  static MIN_LOOKAHEAD_MS = 0.0;
  static MAX_LOOKAHEAD_MS = 5.0;
  static MIN_MAKEUP_DB = -12.0;
  static MAX_MAKEUP_DB = 24.0;
  static MIN_WHISPER_BOOST_DB = 0.0;
  static MAX_WHISPER_BOOST_DB = 12.0;
  static MIN_YELL_TAME_PCT = 0.0;
  static MAX_YELL_TAME_PCT = 100.0;
  static MIN_TARGET_VOL_DB = -12.0;
  static MAX_TARGET_VOL_DB = 12.0;
  static MIN_RMS_WINDOW_MS = 2.0;
  static MAX_RMS_WINDOW_MS = 30.0;
  static MIN_SIDECHAIN_HPF_HZ = 0.0;
  static MAX_SIDECHAIN_HPF_HZ = 250.0;

  // Calibrated factory defaults ("balanced" streamer preset)
  static DEFAULT_THRESH_DB = -20.0;
  static DEFAULT_RATIO = 3.5;
  static DEFAULT_KNEE_DB = 6.0;
  static DEFAULT_ATTACK_MS = 12.0;
  static DEFAULT_RELEASE_MS = 100.0;
  static DEFAULT_LOOKAHEAD_MS = 0.0;
  static DEFAULT_MAKEUP_DB = 2.5;
  static DEFAULT_WHISPER_BOOST_DB = 4.5;
  static DEFAULT_YELL_TAME_PCT = 45.0;
  static DEFAULT_TARGET_VOL_DB = 0.0;
  static DEFAULT_RMS_WINDOW_MS = 10.0;
  static DEFAULT_SIDECHAIN_HPF_HZ = 100.0;
  static DEFAULT_AUTO_RELEASE = true;

  // LevelDetectMode members
  static DETECT_MODE_RMS: DetectMode = 'RMS';
  static DETECT_MODE_PEAK: DetectMode = 'Peak';

  /** The level display of Basic: its bar starts here, and at or below it the text says silence. */
  static METER_FLOOR_DB = -60.0;
  /** A smaller reduction is not worth calling "Compressing". */
  static COMPRESSING_GAIN_REDUCTION_DB = -0.3;
  /** From these boosts the whisper lift is called "Moderate" and "Heavy". */
  static MODERATE_WHISPER_BOOST_DB = 4;
  static HEAVY_WHISPER_BOOST_DB = 8;
  /** From these amounts the yell limit is called "Heavy" and "Iron Clamp". */
  static HEAVY_YELL_TAME_PCT = 45;
  static IRON_CLAMP_YELL_TAME_PCT = 75;

  // CompressorTelemetryKeys consumed by the popup readouts
  static TELEM_INPUT_DBFS = 'input_dbfs';
  static TELEM_OUTPUT_DBFS = 'output_dbfs';
  static TELEM_GAIN_REDUCTION_DB = 'gain_reduction_db';
  static TELEM_MOMENTARY_LUFS = 'momentary_lufs';
  static TELEM_IS_COMPRESSING = 'is_compressing';
  static TELEM_IS_BOOSTING_WHISPERS = 'is_boosting_whispers';
  static TELEM_WHISPER_BOOST_DB = 'whisper_boost_db';
  static TELEM_EFFECTIVE_THRESH_DB = 'effective_thresh_db';
  static TELEM_EFFECTIVE_RATIO = 'effective_ratio';

  // KWeightingLoudnessMeter absolute gate (DspBaseConstants.SILENCE_DBFS floor)
  static LUFS_SILENCE_GATE = -70.0;
  static LUFS_NO_READING_TEXT = '-- LUFS';
}
