// The choice "live card above the sub-tabs, or a tab of its own", without the page so that it can be tested.
// The height the dialog needs is only known while the card really is above the tabs. It is measured then and
// remembered, never estimated while the card is a tab: an estimate below the real height would move the card
// back and forth without end.
const ROUNDING = 1;

/** Whether the live card fits above the tabs, with what that was decided from. */
export interface LiveCardRoom {
  crowded: boolean; // true: the live card is a tab
  needed: number | null; // body height measured with the card above the tabs
  cards: number; // cards of the whole dialog when it was measured
}

/** What can be measured of the dialog now. */
export interface DialogSight {
  room: number; // the most the dialog's body can be
  cards: number; // cards of the whole dialog now, wherever the live card is
  measured: number | null; // body height needed, null while the card is a tab and cannot be measured
}

export const FRESH_ROOM: LiveCardRoom = { crowded: false, needed: null, cards: 0 };

/**
 * Count every card of the dialog's body, the live card included. The count must stay the same when the card moves:
 * a count of the cards in tabs only would change with every move and send the card back and forth without end.
 */
export function countDialogCards(body: Pick<ParentNode, 'querySelectorAll'>): number {
  return body.querySelectorAll('.ra-param-card').length;
}

/** Decide again from the last answer and what is seen now. */
export function nextLiveCardRoom(last: LiveCardRoom, seen: DialogSight): LiveCardRoom {
  // Other cards than measured: the remembered height is of another dialog, so put the card up and measure.
  if (seen.measured === null && seen.cards !== last.cards) return { crowded: false, needed: null, cards: seen.cards };
  const needed = seen.measured ?? last.needed;
  return { crowded: needed !== null && needed > seen.room + ROUNDING, needed, cards: seen.cards };
}
