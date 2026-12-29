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
