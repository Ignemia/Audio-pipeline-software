// The choices of the limiter's dialog that set more than one value.
import { reactionTiming } from '../constants/limiterUiConstants.ts';
import type { LimiterReactionMode } from '../types/nodeChoices.ts';
import { applyPopupChoice, clearPresetSelection } from './wsPopup';
import { popup } from './wsState';

/** Take the limiter's highest level. */
export function handleLimiterCeiling(value: number): boolean {
  const nodeState = popup.tempState;
  if (!nodeState) return false;
  nodeState.ceiling = value;
  clearPresetSelection();
  return true;
}

/** Choose how fast the limiter reacts. */
export function setLimiterReaction(mode: LimiterReactionMode): boolean {
  return applyPopupChoice({ reactionMode: mode, ...reactionTiming(mode) });
}
