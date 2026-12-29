// Constants, preset lists and texts of the DSP panels, aligned with the backend.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { APP_SAMPLE_RATE } from './audioConstants.ts';

export interface PresetOption {
  label: string;
  values: Record<string, unknown>;
}

/** Shown in place of a level that is below what the meters read. */
export const SILENCE_TEXT = 'Silence';

/** The scale of the level bars of the input and output, on the card and in the dialog. */
export class LevelMeterUiConstants {
  static FLOOR_DBFS = -80.0;
  /** Stands for a level that nothing reports. */
  static NO_LEVEL_DBFS = -120.0;
  /** A peak this close to full scale counts as clipping. */
  static CLIP_PEAK_DBFS = -0.05;
}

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
}

/** Echo cancellation values of the live telemetry. */
export class AecUiConstants {
  static TELEM_ERLE_DB = 'erle_db';
  static TELEM_LOOPBACK_DBFS = 'loopback_dbfs';
  static TELEM_LOOPBACK_ACTIVE = 'loopback_active';
  static TELEM_STATE = 'aec_state';
  static TELEM_HOWL_BINS = 'howl_bins_suppressed';
  static TELEM_DEREVERB_DB = 'dereverb_reduction_db';
  static TELEM_DTD_ACTIVE = 'dtd_active';
  static TELEM_DELAY_MS = 'estimated_delay_ms';
  static TELEM_DELAY_LOCKED = 'delay_locked';
  static STATE_IDLE = 'IDLE_NO_REF';
}

/* =========================================================================
 * Backend-Aligned DSP Constants (GUI mirrors of the authoritative Python source)
 *
 * The mirrored ranges, defaults and keys below follow the Python implementation and
 * are changed there first. Sources:
 *   Compressor : src/dsp_nodes/compressor/: compressor_constants (CompressorConstants),
 *                compressor_param_keys, compressor_telemetry_keys,
 *                enums.py (CompressorDetectMode / CompressorPresetId),
 *                compressor_preset_catalog (CompressorPresetCatalog),
 *                compressor_macro_mapper (CompressorMacroMapper.s_ResolveBasic),
 *                src/dsp_math/soft_knee_curve (SoftKneeCurve.s_ReductionDb)
 *   Limiter    : src/dsp_nodes/limiter/: limiter_constants (LimiterConstants),
 *                limiter_param_keys, limiter_telemetry_keys,
 *                enums.py (LimiterReactionMode / LimiterPresetId),
 *                limiter_preset_catalog (LimiterPresetCatalog);
 *                src/dsp_output_controls/level_stage_constants (LevelStageConstants)
 *   Noise gate : src/dsp_nodes/gate/gate_constants (GateConstants)
 *   Echo       : src/dsp_nodes/aec/aec_parameter_config (Basic macros)
 *   Defaults   : src/config/default_settings_factory
 *                (DefaultSettingsFactory.DEFAULT_NODE_PARAMS)
 *   DSP health : src/audio/audio_engine_service (AudioEngineService.m_get_dsp_health),
 *                src/dsp_core/node_fault_state (NodeFaultState.m_to_dict)
 * ========================================================================= */
/** Mirrors HpfSlopeOrder in src/dsp_nodes/highpass/enums.py. */
export type HpfSlope = '6 dB/oct' | '12 dB/oct' | '18 dB/oct' | '24 dB/oct';

/** High-pass popup: the cutoff slider and the curve sketch (pixel values) share these. */
export class HpfUiConstants {
  // HpfSlopeOrder members
  static SLOPE_ORDER_1: HpfSlope = '6 dB/oct';
  static SLOPE_ORDER_2: HpfSlope = '12 dB/oct';
  static SLOPE_ORDER_3: HpfSlope = '18 dB/oct';
  static SLOPE_ORDER_4: HpfSlope = '24 dB/oct';

  static MIN_CUTOFF_HZ = 20;
  static MAX_CUTOFF_HZ = 300;
  static DEFAULT_CUTOFF_HZ = 85;
  /** Butterworth response: maximally flat, the neutral resonance. */
  static NEUTRAL_Q = 0.707;

  static CURVE_WIDTH_SHARE = 0.7;
  static CURVE_LEFT_PX = 20;
  static CURVE_LINE_PX = 2.5;
  static STOP_BAND_BOTTOM_PX = 8;
  static KNEE_BOTTOM_PX = 10;
  static KNEE_WIDTH_PX = 20;
  static PASS_BAND_TOP_PX = 30;
  static CUTOFF_DASH_PX = 3;
}

/** Mirrors GateDetectMode in src/dsp_nodes/gate/enums.py. */
export type GateDetectMode = 'RMS' | 'Peak';

/** Noise gate: detector modes, room calibration and the close level of the Basic view. */
export class GateUiConstants {
  // GateDetectMode members
  static DETECT_MODE_RMS: GateDetectMode = 'RMS';
  static DETECT_MODE_PEAK: GateDetectMode = 'Peak';
  /** Waited on top of the calibration before its result is read. */
  static CALIBRATION_MARGIN_MS = 150;
  static MIN_THRESH_DB = -80;
  /** Basic view: the gate closes this far below where it opens. */
  static BASIC_HYSTERESIS_DB = 6;
}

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

  // CompressorDetectMode members
  static DETECT_MODE_RMS = 'RMS';
  static DETECT_MODE_PEAK = 'Peak';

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
  static REACTION_FAST = 'fast';
  static REACTION_SMOOTH = 'smooth';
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
  static NO_READING_DBTP_TEXT = '-- dBTP';
  static NO_READING_DB_TEXT = '-- dB';

  /** A level as a place on the meter lane, held inside its ends. */
  static dbToMeterPct(db: number): number {
    const span = LimiterUiConstants.METER_MAX_DB - LimiterUiConstants.METER_MIN_DB;
    const raw = ((db - LimiterUiConstants.METER_MIN_DB) / span) * 100.0;
    return clampNumber(raw, LimiterUiConstants.METER_MIN_PCT, LimiterUiConstants.METER_MAX_PCT);
  }

  /** The times a reaction mode stands for. */
  static reactionTiming(mode: string): { release: number; lookahead: number; holdMs: number } {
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
}

/** Echo canceller, Basic view: what one strength (percent) stands for. */
export class AecMacroUiConstants {
  static DEFAULT_STRENGTH_PCT = 75;
  static STEP_SIZE_BASE = 0.1;
  static STEP_SIZE_SPAN = 0.45;
  static RES_DEPTH_SPAN_DB = 22.0;
  static DTD_BASE = 0.45;
  static DTD_SPAN = 0.3;
}

export class CompressorMacroUiMapper {
  // Decoupled Basic-mode macro mapping (CompressorConstants BASIC_*)
  static BASIC_PCT_DIVISOR = 100.0;
  static BASIC_THRESH_BASE_DB = -16.0;
  static BASIC_THRESH_SLOPE_DB = 0.06;
  static BASIC_RATIO_BASE = 2.0;
  static BASIC_RATIO_LIN = 2.0;
  static BASIC_RATIO_QUAD = 4.0;
  static BASIC_ATTACK_BASE_MS = 22.0;
  static BASIC_ATTACK_SPAN_MS = 18.0;
  static BASIC_MAKEUP_GR_WEIGHT = 0.75;
  static BASIC_MAKEUP_BIAS_DB = 1.5;
  static BASIC_MAKEUP_MIN_DB = 0.0;
  static BASIC_MAKEUP_MAX_DB = 18.0;
  static NOMINAL_SPEECH_REF_DBFS = -18.0;
  static DISPLAY_DECIMALS = 10.0;

  /** The value held between two limits. */
  static clamp(value: number, min: number, max: number): number {
    return clampNumber(value, min, max);
  }

  /** A value rounded for the display. */
  static round1(value: number): number {
    return Math.round(value * CompressorMacroUiMapper.DISPLAY_DECIMALS) / CompressorMacroUiMapper.DISPLAY_DECIMALS;
  }

  /** Mirror of SoftKneeCurve.s_ReductionDb() (src/dsp_math/soft_knee_curve) */
  static nominalGrDb(threshDb: number, ratio: number, kneeDb: number): number {
    if (ratio <= 1.0) return 0.0;
    const invSlope = 1.0 - (1.0 / ratio);
    const delta = CompressorMacroUiMapper.NOMINAL_SPEECH_REF_DBFS - threshDb;
    if (kneeDb <= 0.0) {
      return delta > 0.0 ? Math.max(0.0, invSlope * delta) : 0.0;
    }
    const halfW = 0.5 * kneeDb;
    if (delta < -halfW) return 0.0;
    if (delta > halfW) return Math.max(0.0, invSlope * delta);
    return Math.max(0.0, (invSlope * Math.pow(delta + halfW, 2)) / (2.0 * kneeDb));
  }

  /** Mirror of CompressorMacroMapper.s_ResolveBasic() */
  static resolveBasic(whisperBoostDb: number, yellTamePct: number, targetVolDb: number, kneeDb: number, releaseMs: number): Record<string, number> {
    const yellTame = CompressorMacroUiMapper.clamp(
      yellTamePct,
      CompressorUiConstants.MIN_YELL_TAME_PCT,
      CompressorUiConstants.MAX_YELL_TAME_PCT
    );
    const yellTameNorm = yellTame / CompressorMacroUiMapper.BASIC_PCT_DIVISOR;
    const whisperBoost = CompressorMacroUiMapper.clamp(
      whisperBoostDb,
      CompressorUiConstants.MIN_WHISPER_BOOST_DB,
      CompressorUiConstants.MAX_WHISPER_BOOST_DB
    );
    const targetVolume = CompressorMacroUiMapper.clamp(
      targetVolDb,
      CompressorUiConstants.MIN_TARGET_VOL_DB,
      CompressorUiConstants.MAX_TARGET_VOL_DB
    );
    const threshDb = CompressorMacroUiMapper.BASIC_THRESH_BASE_DB
      - (CompressorMacroUiMapper.BASIC_THRESH_SLOPE_DB * yellTame);
    const ratio = CompressorMacroUiMapper.BASIC_RATIO_BASE
      + (CompressorMacroUiMapper.BASIC_RATIO_LIN * yellTameNorm)
      + (CompressorMacroUiMapper.BASIC_RATIO_QUAD * yellTameNorm * yellTameNorm);
    const attackMs = CompressorMacroUiMapper.BASIC_ATTACK_BASE_MS
      - (CompressorMacroUiMapper.BASIC_ATTACK_SPAN_MS * yellTameNorm);
    const grRef = CompressorMacroUiMapper.nominalGrDb(threshDb, ratio, kneeDb);
    const rawMakeup = (CompressorMacroUiMapper.BASIC_MAKEUP_GR_WEIGHT * grRef)
      + CompressorMacroUiMapper.BASIC_MAKEUP_BIAS_DB + targetVolume;
    return {
      thresh: CompressorMacroUiMapper.round1(threshDb),
      ratio: CompressorMacroUiMapper.round1(ratio),
      attack: CompressorMacroUiMapper.round1(attackMs),
      makeup: CompressorMacroUiMapper.round1(
        CompressorMacroUiMapper.clamp(
          rawMakeup,
          CompressorMacroUiMapper.BASIC_MAKEUP_MIN_DB,
          CompressorMacroUiMapper.BASIC_MAKEUP_MAX_DB
        )
      ),
      knee: kneeDb,
      release: releaseMs,
      whisperBoost,
      yellTame,
      targetVol: targetVolume
    };
  }

  /**
   * The yell clamp amount that a ratio stands for, for a state that holds
   * Advanced DSP params but no Basic macros.
   */
  static yellTameFromRatio(ratio: number): number {
    const discriminant = 1.0 + (4.0 * (ratio - CompressorMacroUiMapper.BASIC_RATIO_BASE));
    if (discriminant <= 0.0) return CompressorUiConstants.MIN_YELL_TAME_PCT;
    const yellTameNorm = (-1.0 + Math.sqrt(discriminant)) / 4.0;
    const raw = yellTameNorm * CompressorMacroUiMapper.BASIC_PCT_DIVISOR;
    return CompressorMacroUiMapper.clamp(Math.round(raw / 5.0) * 5.0,
      CompressorUiConstants.MIN_YELL_TAME_PCT, CompressorUiConstants.MAX_YELL_TAME_PCT);
  }
}

// 1:1 mirror of CompressorPresetCatalog.PRESETS (backend order preserved).
export class CompressorPresetUiCatalog {
  static PRESETS: Record<string, PresetOption> = {
    balanced: {
      label: '⚖️ Balanced Streamer · Natural Speaking Dynamics',
      values: {
        thresh: -20.0, ratio: 3.5, knee: 6.0, attack: 12.0, release: 100.0, lookahead: 0.0,
        makeup: 2.5, whisperBoost: 4.5, yellTame: 45.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    uniform: {
      label: '🎙️ Uniform Vocal · Boost Whispers & Cap Yells',
      values: {
        thresh: -24.0, ratio: 4.5, knee: 8.0, attack: 8.0, release: 90.0, lookahead: 0.0,
        makeup: 4.0, whisperBoost: 7.0, yellTame: 70.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 10.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    whispers: {
      label: '🌙 Boost Whispers · Late Night & Quiet Speech',
      values: {
        thresh: -26.0, ratio: 3.5, knee: 10.0, attack: 12.0, release: 110.0, lookahead: 0.0,
        makeup: 4.5, whisperBoost: 9.0, yellTame: 35.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 12.0, sidechainHpfHz: 100.0, autoRelease: true
      }
    },
    yells: {
      label: '🛡️ Limit Yells · Rage Screams & Laugh Tamer',
      values: {
        thresh: -16.0, ratio: 7.0, knee: 4.0, attack: 4.0, release: 65.0, lookahead: 0.0,
        makeup: 1.5, whisperBoost: 1.5, yellTame: 90.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 5.0, sidechainHpfHz: 120.0, autoRelease: true
      }
    },
    broadcast: {
      label: '📻 Pro Broadcast Radio · Tight FM Presence',
      values: {
        thresh: -21.0, ratio: 4.0, knee: 8.0, attack: 10.0, release: 110.0, lookahead: 0.0,
        makeup: 3.5, whisperBoost: 4.0, yellTame: 60.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 10.0, sidechainHpfHz: 90.0, autoRelease: true
      }
    },
    gentle: {
      label: '🍃 Gentle Natural Voice · Minimal Leveling',
      values: {
        thresh: -15.0, ratio: 2.2, knee: 6.0, attack: 18.0, release: 130.0, lookahead: 0.0,
        makeup: 1.0, whisperBoost: 0.0, yellTame: 15.0, targetVol: 0.0,
        detectMode: CompressorUiConstants.DETECT_MODE_RMS, rmsWindowMs: 15.0, sidechainHpfHz: 80.0, autoRelease: true
      }
    }
  };
}

// 1:1 mirror of LimiterPresetCatalog.PRESETS (backend order preserved).
export class LimiterPresetUiCatalog {
  static PRESETS: Record<string, PresetOption> = {
    gamer_scream: {
      label: '🎮 Gamer Scream Shield (-1.0 dBTP · Fast 35 ms)',
      values: {
        ceiling: -1.0, lookahead: 1.5, holdMs: 0.5, release: 35.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    },
    opus_discord_safe: {
      label: '💬 Opus / Discord Safe (-1.5 dBTP · Encoder Headroom)',
      values: {
        ceiling: -1.5, lookahead: 1.5, holdMs: 0.75, release: 40.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    },
    headphone_safe: {
      label: '🎧 Headphone / IEM Ear Guard (-3.0 dBTP · Ultra-Safe)',
      values: {
        ceiling: -3.0, lookahead: 2.0, holdMs: 1.0, release: 50.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    },
    broadcast_master: {
      label: '📻 Uniform Broadcast Master (-1.0 dBTP · Smooth 75 ms)',
      values: {
        ceiling: -1.0, lookahead: 3.0, holdMs: 1.0, release: 75.0,
        reactionMode: LimiterUiConstants.REACTION_SMOOTH, truePeak: true, autoRelease: true
      }
    },
    loud_max: {
      label: '⚡ Maximum Digital Loudness (-0.3 dBTP · True Peak)',
      values: {
        ceiling: -0.3, lookahead: 1.0, holdMs: 0.5, release: 40.0,
        reactionMode: LimiterUiConstants.REACTION_FAST, truePeak: true, autoRelease: true
      }
    }
  };

  // Distinct ceilings of LimiterPresetCatalog.PRESETS, deepest first.
  static CEILING_CHIPS: Array<{ db: number; label: string }> = [
    { db: -3.0, label: 'Headphones (-3.0 dBFS)' },
    { db: -1.5, label: 'Opus / Discord (-1.5 dBFS)' },
    { db: -1.0, label: 'Gamer / Broadcast (-1.0 dBFS)' },
    { db: -0.3, label: 'Loud Max (-0.3 dBFS)' }
  ];
}

// GET /api/state dsp_health + dsp_errors payload keys (AudioEngineService.get_dsp_health,
// AudioEngineConstants KEY_*, ApiResponseKeys, NodeFaultConstants KEY_*).
export class DspHealthUiConstants {
  static HEALTH_KEY = 'dsp_health';
  static ERRORS_KEY = 'dsp_errors';
  static KEY_DEGRADED = 'degraded';
  static KEY_CONSECUTIVE = 'consecutive_errors';
  static KEY_BYPASSED_NODES = 'bypassed_nodes';
  static KEY_FAILING_NODES = 'failing_nodes';
  static KEY_FAULTED_NODES = 'faulted_nodes';
  static KEY_ERROR_COUNT = 'count';
  static readonly KEY_LAST_ERROR = 'last_error';
  static readonly KEY_NODE_ID = 'node_id';
  static readonly KEY_TOTAL_FAILURES = 'total_failures';
  static readonly KEY_ACTIVE = 'active';

  static LABEL_HEALTHY = 'DSP Healthy';
  static LABEL_DEGRADED = 'DSP Degraded';
  static LABEL_FAULTS = 'DSP Faults';
  static BADGE_AUTO_BYPASS = 'AUTO-BYPASS';
  static BADGE_FAULT = 'FAULT';
  static BADGE_RECOVERED = 'RECOVERED';
  static TOOLTIP_HEALTHY = 'All DSP nodes processed the last block without a contained failure.';
  static TOOLTIP_UNKNOWN = 'DSP health unavailable: the app did not report it.';
}
