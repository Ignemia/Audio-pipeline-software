// The response of the high-pass, for the curve in its dialog. The analog form of HighPassSosDesigner
// (src/dsp_math); far below the Nyquist frequency the filter that runs has the same response.
// tests/test_dsp/test_webapp_hpf_parity.py compares the two.
import { HpfUiConstants, type HpfSlope } from '../constants/hpfUiConstants.ts';

/** The stages of one slope: a first-order one or not, and the Q of each second-order one. */
interface HpfStages {
  firstOrder: boolean;
  stageQs: readonly number[];
}

// The Q setting scales the last stage: 1 / sqrt(2) leaves the Butterworth response.
const BUTTERWORTH_STAGE_3_Q = 1;
const BUTTERWORTH_STAGE_4_LOW_Q = 0.541196;
const BUTTERWORTH_STAGE_4_HIGH_Q = 1.306563;

/** The stages of a slope with this Q setting. */
function stagesOf(slope: HpfSlope, qFactor: number): HpfStages {
  const resonance = qFactor * Math.SQRT2;
  switch (slope) {
    case HpfUiConstants.SLOPE_ORDER_1: return { firstOrder: true, stageQs: [] };
    case HpfUiConstants.SLOPE_ORDER_2: return { firstOrder: false, stageQs: [qFactor] };
    case HpfUiConstants.SLOPE_ORDER_4:
      return { firstOrder: false, stageQs: [BUTTERWORTH_STAGE_4_LOW_Q, BUTTERWORTH_STAGE_4_HIGH_Q * resonance] };
    default: return { firstOrder: true, stageQs: [BUTTERWORTH_STAGE_3_Q * resonance] };
  }
}

/** The gain in dB of the high-pass at a frequency above 0 Hz. */
export function hpfGainDb(frequencyHz: number, cutoffHz: number, slope: HpfSlope, qFactor: number): number {
  const { firstOrder, stageQs } = stagesOf(slope, qFactor);
  const square = (frequencyHz / cutoffHz) ** 2;
  let power = firstOrder ? square / (1 + square) : 1;
  for (const stageQ of stageQs) power *= square ** 2 / ((1 - square) ** 2 + square / stageQ ** 2);
  return 10 * Math.log10(power);
}
