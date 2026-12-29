// The keys of Compare.
import { comparePlayer } from './comparePlayer.ts';
import { ReviewConstants } from './ReviewConstants.ts';
import { review } from './reviewState.ts';

/** Play, choose a track or repeat, unless the key belongs to the browser or to a field. */
export function onReviewKeydown(e: KeyboardEvent): void {
  if (e.ctrlKey || e.altKey || e.metaKey) return; // a shortcut of the browser
  const target = e.target as HTMLElement | null;
  if (target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return;
  if (e.code === 'Space') {
    e.preventDefault();
    comparePlayer.togglePlay();
  } else if (e.key === 'a' || e.key === 'A') comparePlayer.setActiveTrack(ReviewConstants.TRACK_A);
  else if (e.key === 'b' || e.key === 'B') comparePlayer.setActiveTrack(ReviewConstants.TRACK_B);
  else if (e.key === 't' || e.key === 'T') {
    comparePlayer.setActiveTrack(review.activeTrack === ReviewConstants.TRACK_A ? ReviewConstants.TRACK_B : ReviewConstants.TRACK_A);
  } else if (e.key === 'l' || e.key === 'L') comparePlayer.toggleLoop();
}
