// The choices of the limiter's dialog that set more than one value.
import { LimiterUiConstants } from '../constants/limiterUiConstants.ts';
import { reactionTiming } from './limiterReaction.ts';
import { applyPopupToggle, clearPresetSelection } from './wsPopup';
import { popup } from './wsState';

/** Take the limiter's highest level. */
export function handleLimiterCeiling(val: string | number): boolean {
  const nodeState = popup.tempState;
  if (!nodeState) return false;
  nodeState.ceiling = parseFloat(String(val));
  clearPresetSelection();
  return true;
}

/** Choose how fast the limiter reacts. */
export function setLimiterReaction(mode: string): boolean {
  const nodeState = popup.tempState;
  if (!nodeState) return false;
  const nextMode = mode === LimiterUiConstants.REACTION_SMOOTH ? LimiterUiConstants.REACTION_SMOOTH : LimiterUiConstants.REACTION_FAST;
  const timing = reactionTiming(nextMode);
  nodeState.release = timing.release;
  nodeState.lookahead = timing.lookahead;
  nodeState.holdMs = timing.holdMs;
  return applyPopupToggle('reactionMode', nextMode);
}
