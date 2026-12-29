import { APP_SAMPLE_RATE } from './audioConstants.ts';

/** Numbers of the reference microphone and noise cancelling cards. */
export class AncUiConstants {
  /** Sound travels this far in one millisecond. */
  static SOUND_CM_PER_MS = 34.3;
  static SAMPLES_PER_MS = APP_SAMPLE_RATE / 1000;
  /** The longest delay compensation the sliders offer. */
  static MAX_DELAY_COMP_MS = 15;
  /** "Phase Match" is not measured: the card works it out from the strength setting alone. */
  static PHASE_MATCH_PCT_PER_STRENGTH = 0.95;
  static PHASE_MATCH_BASE_PCT = 4;
}
