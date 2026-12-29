// The words for how the limiter lets go again after a loud sound.
import { LimiterUiConstants } from '../constants/dspUiConstants.ts';

/** The reaction in words, with the release time the node really uses. */
export function reactionText(mode: string, releaseMs: number): string {
  const name = mode === LimiterUiConstants.REACTION_FAST ? 'Instant' : 'Smooth';
  return `${name} (${releaseMs.toFixed(0)} ms)`;
}
