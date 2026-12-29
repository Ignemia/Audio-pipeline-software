// The numbers behind the speech gate dialog: the thresholds one sensitivity stands for and the
// logarithmic sliders. SpeechGateConstants and SpeechGateParameterConfig of
// src/dsp_nodes/speech_gate are the source; tests/test_dsp/test_webapp_speech_gate_parity.py
// compares them.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { logRatio, logValue } from './logScale.ts';

/** The look-ahead (pre-roll), 20 ms to 4 s. */
export const LOOKAHEAD_MIN_MS = 20;
export const LOOKAHEAD_MAX_MS = 4000;
export const LOOKAHEAD_DEFAULT_MS = 120;
/** The Minimum Speech Time slider, 20 ms to 3 s, so the short end stays precise. */
export const ONSET_MIN_MS = 20;
export const ONSET_MAX_MS = 3000;
/** Places of a logarithmic slider. */
export const LOG_SLIDER_STEPS = 1000;

// on = 0.80 - 0.60 s/100 (clamped 0.06..0.95), off = max(0.01, on - 0.15)
const SENS_ON_AT_ZERO = 0.8;
const SENS_ON_SPAN = 0.6;
const SENS_OFF_GAP = 0.15;
const ON_MIN = 0.06;
const ON_MAX = 0.95;
const OFF_FLOOR = 0.01;
const THRESH_GAP_MIN = 0.05;

/** The open and close probabilities of a sensitivity from 0 to 100. */
export function sensitivityThresholds(sensitivity: number): { onThresh: number; offThresh: number } {
  const on = clampNumber(SENS_ON_AT_ZERO - (SENS_ON_SPAN * sensitivity) / 100, ON_MIN, ON_MAX);
  return {
    onThresh: Math.round(on * 1000) / 1000,
    offThresh: Math.round(Math.max(OFF_FLOOR, on - SENS_OFF_GAP) * 1000) / 1000,
  };
}

/**
 * The sensitivity an open probability stands for. The node runs the probability; a preset or the Advanced
 * view sets it without a sensitivity, so the slider reads it from here.
 */
export function sensitivityOf(onThresh: number): number {
  return Math.round(clampNumber(((SENS_ON_AT_ZERO - onThresh) / SENS_ON_SPAN) * 100, 0, 100));
}

/** The highest close probability an open probability allows. */
export function closeThresholdLimit(onThresh: number): number {
  return Math.round(Math.max(OFF_FLOOR, onThresh - THRESH_GAP_MIN) * 1000) / 1000;
}

/** The place of a time on its logarithmic slider. */
function placeOf(ms: number, min: number, max: number): number {
  return Math.round(logRatio(Math.max(min, ms), min, max) * LOG_SLIDER_STEPS);
}

/** The place of the Minimum Speech Time. */
export function onsetToPlace(ms: number): number {
  return placeOf(ms, ONSET_MIN_MS, ONSET_MAX_MS);
}

/** The Minimum Speech Time of a slider place, in round steps. */
export function placeToOnset(place: number): number {
  const ms = logValue(place / LOG_SLIDER_STEPS, ONSET_MIN_MS, ONSET_MAX_MS);
  const step = ms < 200 ? 5 : 10;
  return clampNumber(Math.round(ms / step) * step, ONSET_MIN_MS, ONSET_MAX_MS);
}

/** The place of the look-ahead. */
export function lookaheadToPlace(ms: number): number {
  return placeOf(ms, LOOKAHEAD_MIN_MS, LOOKAHEAD_MAX_MS);
}

/** The step the look-ahead is rounded to: finer for short times. */
function lookaheadStep(ms: number): number {
  if (ms < 200) return 5;
  return ms < 1000 ? 10 : 50;
}

/** The look-ahead of a slider place, in round steps. */
export function placeToLookahead(place: number): number {
  const ms = logValue(place / LOG_SLIDER_STEPS, LOOKAHEAD_MIN_MS, LOOKAHEAD_MAX_MS);
  const step = lookaheadStep(ms);
  return clampNumber(Math.round(ms / step) * step, LOOKAHEAD_MIN_MS, LOOKAHEAD_MAX_MS);
}

/** A time as milliseconds or seconds. */
export function durationText(ms: number): string {
  return ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${Math.round(ms)} ms`;
}
