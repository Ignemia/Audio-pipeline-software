// How the limiter lets go again after a loud sound: the times of a mode and the words for it.
import { LimiterUiConstants } from '../constants/limiterUiConstants.ts';
import type { LimiterReactionMode } from '../types/nodeChoices.ts';

/** The times a reaction mode stands for. */
export function reactionTiming(mode: LimiterReactionMode): { release: number; lookahead: number; holdMs: number } {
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

/** The reaction in words, with the release time the node really uses. */
export function reactionText(mode: LimiterReactionMode, releaseMs: number): string {
  const name = mode === LimiterUiConstants.REACTION_FAST ? 'Instant' : 'Smooth';
  return `${name} (${releaseMs.toFixed(0)} ms)`;
}
