// Constants of the A/B comparison of recorded takes.
import type { ReviewTrack } from '../types/review';
import { WAVE_THEME } from '../workstation/eqTheme.ts';

/** What differs between the two tracks: its letter, waveform colour and the element ids only one of them has. */
export interface ReviewTrackInfo {
  letter: 'a' | 'b';
  color: string;
  titleId?: string;
  timeId?: string;
}

/** Addresses, tracks and timings of the Compare page. */
export class ReviewConstants {
  static API_RECORDINGS = '/api/recordings';
  static SWITCH_RAMP_SEC = 0.005;
  static TRACK_A: ReviewTrack = 'raw';
  static TRACK_B: ReviewTrack = 'proc';
  static TRACKS: Record<ReviewTrack, ReviewTrackInfo> = {
    raw: { letter: 'a', color: WAVE_THEME.trackA, timeId: 'time-readout' },
    proc: { letter: 'b', color: WAVE_THEME.trackB, titleId: 'track-b-title' },
  };
  static COLOR_GRID = WAVE_THEME.grid;
  static COLOR_PLAYHEAD = WAVE_THEME.playhead;
}
