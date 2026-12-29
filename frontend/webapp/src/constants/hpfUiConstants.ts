import type { SliderRange } from './sliderRange.ts';

/** Mirrors HpfSlopeOrder in src/dsp_nodes/highpass/enums.py. */
export type HpfSlope = '6 dB/oct' | '12 dB/oct' | '18 dB/oct' | '24 dB/oct';

/** High-pass popup: the ranges of the sliders and the axes of the curve. */
export class HpfUiConstants {
  // HpfSlopeOrder members
  static SLOPE_ORDER_1: HpfSlope = '6 dB/oct';
  static SLOPE_ORDER_2: HpfSlope = '12 dB/oct';
  static SLOPE_ORDER_3: HpfSlope = '18 dB/oct';
  static SLOPE_ORDER_4: HpfSlope = '24 dB/oct';

  static readonly CUTOFF_SLIDER: SliderRange = { min: 20, max: 300, step: 5 };
  static readonly Q_SLIDER: SliderRange = { min: 0.5, max: 2, step: 0.05 };
  static DEFAULT_CUTOFF_HZ = 85;
  static DEFAULT_SLOPE: HpfSlope = HpfUiConstants.SLOPE_ORDER_3;
  /** Butterworth response: maximally flat, the neutral resonance. */
  static NEUTRAL_Q = 0.707;
  /** A Q this close to the neutral one is taken as it. */
  static NEUTRAL_Q_SNAP = 0.01;

  static PLOT_MIN_HZ = 10;
  static PLOT_MAX_HZ = 1000;
  static PLOT_TOP_DB = 12;
  static PLOT_BOTTOM_DB = -36;
  static CURVE_LINE_PX = 2.5;
  static CUTOFF_DASH_PX = 3;
}
