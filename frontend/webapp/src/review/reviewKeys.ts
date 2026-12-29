// The keys of Compare.
import { comparePlayer } from './comparePlayer.ts';
import { ReviewConstants } from './ReviewConstants.ts';
import { review } from './reviewState.ts';

let reachedByKeys: EventTarget | null = null; // the focused element, if the keyboard brought the focus to it

/**
 * Note whether the element that gets the focus shows it, as one reached with Tab does. It is asked
 * now: a browser also shows the focus of a clicked button as soon as a key is pressed.
 */
export function onReviewFocusin(e: FocusEvent): void {
  const target = e.target as HTMLElement | null;
  reachedByKeys = target?.matches(':focus-visible') ? target : null;
}

/** True for a field that takes text, and for a list. */
function takesTyping(element: HTMLElement): boolean {
  if (element.tagName === 'TEXTAREA' || element.tagName === 'SELECT') return true;
  return element.tagName === 'INPUT' && !ReviewConstants.INPUTS_WITHOUT_TEXT.includes((element as HTMLInputElement).type);
}

/** Play, choose a track or repeat, unless the key belongs to the browser, a field or a button. */
export function onReviewKeydown(e: KeyboardEvent): void {
  if (e.ctrlKey || e.altKey || e.metaKey) return; // a shortcut of the browser
  const target = e.target as HTMLElement | null;
  if (target && takesTyping(target)) return;
  if (e.code === 'Space') {
    if (target?.tagName === 'BUTTON' && target === reachedByKeys) return; // Space presses that button
    e.preventDefault();
    if (!e.repeat) comparePlayer.togglePlay(); // a held key would switch on and off
  } else if (e.repeat) return;
  else if (e.key === 'a' || e.key === 'A') comparePlayer.setActiveTrack(ReviewConstants.TRACK_A);
  else if (e.key === 'b' || e.key === 'B') comparePlayer.setActiveTrack(ReviewConstants.TRACK_B);
  else if (e.key === 't' || e.key === 'T') {
    comparePlayer.setActiveTrack(review.activeTrack === ReviewConstants.TRACK_A ? ReviewConstants.TRACK_B : ReviewConstants.TRACK_A);
  } else if (e.key === 'l' || e.key === 'L') comparePlayer.toggleLoop();
}
