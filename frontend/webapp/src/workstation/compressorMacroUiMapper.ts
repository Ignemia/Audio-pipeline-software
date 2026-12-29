// What the Basic sliders of the compressor stand for. Mirrors compressor_macro_mapper
// (CompressorMacroMapper.s_ResolveBasic) and dsp_math/soft_knee_curve.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { CompressorUiConstants } from '../constants/compressorUiConstants.ts';
import { num } from './apiValues.ts';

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
   * The settings as the node runs them. In Basic it works threshold, ratio, attack and makeup out of the
   * Basic values, so what is stored for Advanced, by a preset for example, is not what is heard.
   */
  static running(state: Record<string, unknown>): Record<string, unknown> {
    if (state.mode !== 'basic' || typeof state.yellTame !== 'number') return state;
    const { thresh, ratio, attack, makeup } = CompressorMacroUiMapper.resolveBasic(
      num(state.whisperBoost, CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB),
      state.yellTame,
      num(state.targetVol, CompressorUiConstants.DEFAULT_TARGET_VOL_DB),
      num(state.knee, CompressorUiConstants.DEFAULT_KNEE_DB),
      num(state.release, CompressorUiConstants.DEFAULT_RELEASE_MS)
    );
    return { ...state, thresh, ratio, attack, makeup };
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
