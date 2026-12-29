// Constants of the A/B comparison of recorded takes.
import type { ReviewTrack } from '../types/review';
import { WAVE_THEME } from '../constants/eqTheme.ts';

/** What differs between the two tracks: its letter, waveform colour and the element ids only one of them has. */
export interface ReviewTrackInfo {
  letter: 'a' | 'b';
  color: string;
  titleId?: string;
  timeId?: string;
}

/** Why a take makes no sound, shown in place of its waveform. */
export const SOUND_NOT_LOADED = 'The sound of this recording could not be loaded. Press ↻ to try again.';
export const NO_SOUND_OUTPUT = 'This browser cannot play the recording.';
/** Said before the reason. */
export const NOT_DELETED = 'The recording was not deleted.';

/** The two measured levels, named the same at each track and in the figures below them. */
export const LOUDEST_TEXT = 'Loudest Moment';
export const AVERAGE_TEXT = 'Average Loudness';

/** Addresses, tracks and timings of the Compare page. */
export class ReviewConstants {
  static SWITCH_RAMP_SEC = 0.005;
  /** An arrow key on the waveform moves this far. */
  static SEEK_STEP_SEC = 1;
  /** Kinds of an input that take no text, so the keys of Compare stay with the page. */
  static INPUTS_WITHOUT_TEXT: readonly string[] = ['range', 'checkbox', 'radio', 'button', 'submit', 'reset', 'color', 'file'];
  static TRACK_A: ReviewTrack = 'raw';
  static TRACK_B: ReviewTrack = 'proc';
  static TRACKS: Record<ReviewTrack, ReviewTrackInfo> = {
    raw: { letter: 'a', color: WAVE_THEME.trackA, timeId: 'ra-time-readout' },
    proc: { letter: 'b', color: WAVE_THEME.trackB, titleId: 'ra-track-b-title' },
  };
  static COLOR_GRID = WAVE_THEME.grid;
  static COLOR_PLAYHEAD = WAVE_THEME.playhead;
}
