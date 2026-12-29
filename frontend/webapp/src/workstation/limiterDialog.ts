// The choices of the limiter's dialog that set more than one value.
import { LimiterUiConstants } from '../constants/limiterUiConstants.ts';
import { reactionTiming } from './limiterReaction.ts';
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
export function setLimiterReaction(mode: string): boolean {
  const nextMode = mode === LimiterUiConstants.REACTION_SMOOTH ? LimiterUiConstants.REACTION_SMOOTH : LimiterUiConstants.REACTION_FAST;
  return applyPopupChoice({ reactionMode: nextMode, ...reactionTiming(nextMode) });
}
