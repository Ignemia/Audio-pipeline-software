// The keys of Compare.
import { comparePlayer } from './comparePlayer.ts';
import { ReviewConstants } from './ReviewConstants.ts';
import { review } from './reviewState.ts';

let reachedByKeys: EventTarget | null = null; // the focused element, if the keyboard brought the focus to it

/**
 * Note whether the element that gets the focus shows it, as one reached with Tab does. It is asked
 * now: a browser also shows the focus of a clicked button as soon as a key is pressed.
 */
export function onReviewFocusin(ev: FocusEvent): void {
  const target = ev.target as HTMLElement | null;
  reachedByKeys = target?.matches(':focus-visible') ? target : null;
}

/** True for a field that takes text, and for a list. */
function takesTyping(element: HTMLElement): boolean {
  if (element.tagName === 'TEXTAREA' || element.tagName === 'SELECT') return true;
  return element.tagName === 'INPUT' && !ReviewConstants.INPUTS_WITHOUT_TEXT.includes((element as HTMLInputElement).type);
}

/** Play, choose a track or repeat, unless the key belongs to the browser, a field or a button. */
export function onReviewKeydown(ev: KeyboardEvent): void {
  if (ev.ctrlKey || ev.altKey || ev.metaKey) return; // a shortcut of the browser
  const target = ev.target as HTMLElement | null;
  if (target && takesTyping(target)) return;
  if (ev.code === 'Space') {
    if (target?.tagName === 'BUTTON' && target === reachedByKeys) return; // Space presses that button
    ev.preventDefault();
    if (!ev.repeat) comparePlayer.togglePlay(); // a held key would switch on and off
  } else if (ev.repeat) return;
  else if (ev.key === 'a' || ev.key === 'A') comparePlayer.setActiveTrack(ReviewConstants.TRACK_A);
  else if (ev.key === 'b' || ev.key === 'B') comparePlayer.setActiveTrack(ReviewConstants.TRACK_B);
  else if (ev.key === 't' || ev.key === 'T') {
    comparePlayer.setActiveTrack(review.activeTrack === ReviewConstants.TRACK_A ? ReviewConstants.TRACK_B : ReviewConstants.TRACK_A);
  } else if (ev.key === 'l' || ev.key === 'L') comparePlayer.toggleLoop();
}
