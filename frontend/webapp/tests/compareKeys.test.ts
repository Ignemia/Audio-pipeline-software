// Which keys Compare takes for itself: by where the focus is, and not again while a key is held.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ReviewConstants as RC } from '../src/review/ReviewConstants.ts';
import { comparePlayer } from '../src/review/comparePlayer.ts';
import { onReviewFocusin, onReviewKeydown } from '../src/review/reviewKeys.ts';
import { review } from '../src/review/reviewState.ts';

let plays = 0;
comparePlayer.togglePlay = (): boolean => ++plays > 0;

/** Press a key on an element; true when Compare keeps it from the browser. */
function pressOn(target: unknown, key: string, repeat = false): boolean {
  let isKept = false;
  const code = key === ' ' ? 'Space' : `Key${key.toUpperCase()}`;
  onReviewKeydown({ key, code, target, repeat, preventDefault: () => (isKept = true) } as unknown as KeyboardEvent);
  return isKept;
}

/** An element as the keys see it; `isShown` says that it shows its focus. */
const element = (tagName: string, type = '', isShown = false) => ({ tagName, type, matches: () => isShown });

test('the keys work after the volume slider and not in a field of text or a list', () => {
  for (const [field, isTaken] of [[element('INPUT', 'range'), true], [element('INPUT', 'text'), false], [element('SELECT'), false]] as const) {
    review.activeTrack = RC.TRACK_B;
    plays = 0;
    pressOn(field, 'a');
    assert.equal(review.activeTrack, isTaken ? RC.TRACK_A : RC.TRACK_B, field.type || field.tagName);
    pressOn(field, ' ');
    assert.equal(plays, isTaken ? 1 : 0, field.type || field.tagName);
  }
});

test('Space presses a button reached with Tab, and plays on a clicked one', () => {
  for (const isShown of [true, false]) {
    const button = element('BUTTON', 'button', isShown);
    onReviewFocusin({ target: button } as unknown as FocusEvent);
    plays = 0;
    assert.equal(pressOn(button, ' '), !isShown, isShown ? 'reached with Tab' : 'clicked');
    assert.equal(plays, isShown ? 0 : 1);
  }
});

test('a held key acts once', () => {
  review.activeTrack = RC.TRACK_A;
  plays = 0;
  pressOn(null, 't', true);
  assert.equal(review.activeTrack, RC.TRACK_A);
  assert.equal(pressOn(null, ' ', true), true, 'the page must not scroll either');
  assert.equal(plays, 0);
});
