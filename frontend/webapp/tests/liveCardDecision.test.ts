// A dialog's live card must settle at every window height: once it is a tab, only a real measurement or
// enough room brings it back.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { countDialogCards, FRESH_ROOM, nextLiveCardRoom, type LiveCardRoom } from '../src/workstation/liveCardDecision.ts';

const NEEDED = 600;

/** Look at the dialog again and again in an unchanged window; count how often the card moves. */
function settle(start: LiveCardRoom, room: number): { last: LiveCardRoom; moves: number } {
  let last = start;
  let moves = 0;
  for (let look = 0; look < 20; look++) {
    const next = nextLiveCardRoom(last, { room, cards: 4, measured: last.crowded ? null : NEEDED });
    if (next.crowded !== last.crowded) moves += 1;
    last = next;
  }
  return { last, moves };
}

test('at every height the card moves at most once, going down and going up', () => {
  let state = FRESH_ROOM;
  const heights = Array.from({ length: 81 }, (_, step) => 560 + step);
  for (const room of [...heights].reverse().concat(heights)) {
    const { last, moves } = settle(state, room);
    assert.ok(moves <= 1, `room ${room}`);
    assert.equal(last.crowded, NEEDED > room + 1, `room ${room}`);
    state = last;
  }
});

/** The body of a dialog whose three cards are all above the tabs, or all in the "Live" tab. */
function gateBody(isLiveTab: boolean): Pick<ParentNode, 'querySelectorAll'> {
  const found = (selector: string): number => (selector.includes('tabpanel') && !isLiveTab ? 0 : 3);
  return { querySelectorAll: (selector: string) => ({ length: found(selector) }) as unknown as NodeListOf<Element> };
}

test('a dialog with all its cards in the live card settles', () => {
  let last = FRESH_ROOM;
  let moves = 0;
  for (let look = 0; look < 20; look++) {
    const measured = last.crowded ? null : NEEDED;
    const next = nextLiveCardRoom(last, { room: 550, cards: countDialogCards(gateBody(last.crowded)), measured });
    if (next.crowded !== last.crowded) moves += 1;
    last = next;
  }
  assert.equal(moves, 1);
  assert.equal(last.crowded, true);
});

test('a dialog with other cards is measured anew', () => {
  const crowded = settle(FRESH_ROOM, 550).last;
  assert.equal(crowded.crowded, true);
  const changed = nextLiveCardRoom(crowded, { room: 550, cards: 2, measured: null });
  assert.deepEqual(changed, { crowded: false, needed: null, cards: 2 });
  assert.equal(nextLiveCardRoom(changed, { room: 550, cards: 2, measured: 500 }).crowded, false);
});

test('a card that is a tab before it was ever measured stays up until it can be measured', () => {
  const first = nextLiveCardRoom(FRESH_ROOM, { room: 300, cards: 4, measured: null });
  const second = nextLiveCardRoom(first, { room: 300, cards: 4, measured: null });
  assert.equal(second.crowded, false);
  assert.equal(second.needed, null);
});
