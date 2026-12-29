// What the Basic strength of the echo canceller sets, and whether it cancels at all.
import { clampNumber } from '../../../shared/src/types/common.ts';
import { AecMacroUiConstants } from '../constants/aecMacroUiConstants.ts';
import { AecUiConstants } from '../constants/aecUiConstants.ts';
import type { NodeBaseState } from '../types/pipeline';
import { settingsOf } from './nodeSettings';
import { popup } from './wsState';

/** Whether echo is cancelled with these settings, as in the app: a strength of 0 % counts only in Basic. */
export function isCancellingEcho(nodeState: NodeBaseState): boolean {
  const { cancelSpeakerLoop, aecStrength, mode } = settingsOf('aec', nodeState);
  return cancelSpeakerLoop && (mode !== 'basic' || aecStrength > 0);
}

/** Set the echo canceller's values from its Basic strength; at 0 % the double-talk sensitivity stays, as in the app. */
export function applyAecBasicMacros(nodeState: NodeBaseState): boolean {
  const pct = clampNumber(settingsOf('aec', nodeState).aecStrength, 0, 100);
  nodeState.aecStrength = pct;
  const { min: lowestStep, max: highestStep } = AecUiConstants.STEP_SIZE_SLIDER;
  if (pct <= 0) {
    nodeState.stepSize = lowestStep;
    nodeState.resDepthDb = 0;
  } else {
    const frac = pct / 100.0;
    const scale = AecMacroUiConstants.STEP_SIZE_SCALE;
    const step = AecMacroUiConstants.STEP_SIZE_BASE + AecMacroUiConstants.STEP_SIZE_SPAN * frac;
    nodeState.stepSize = clampNumber(Math.round(step * scale) / scale, lowestStep, highestStep);
    nodeState.resDepthDb = Math.round(AecMacroUiConstants.RES_DEPTH_SPAN_DB * frac * 100) / 100;
    nodeState.dtdSensitivity = Math.round((AecMacroUiConstants.DTD_BASE + AecMacroUiConstants.DTD_SPAN * frac) * 10000) / 10000;
  }
  return true;
}

/** Take the strength of the slider. */
export function handleAecStrengthInput(strength: number): void {
  const nodeState = popup.tempState;
  if (!nodeState) return;
  nodeState.aecStrength = clampNumber(strength, 0, 100);
  if (popup.configMode !== 'adv') applyAecBasicMacros(nodeState);
}
