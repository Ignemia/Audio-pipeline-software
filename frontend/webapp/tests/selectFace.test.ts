// The open list of a dropdown: the side it went to and whether it is wider than its box.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { noteListShape } from '../src/workstation/selectFace.ts';

interface Place { top: number; left: number }

/** A row of the list at this place. */
const row = (place: Place) => ({ getBoundingClientRect: () => place });

/** Open a dropdown whose box is at (100, 100) and 204 px wide; gives back the classes it got. */
function open(list: { rows: Place[]; chosen: number; focused?: number; width?: number; isOpen?: boolean }): string[] {
  const rows = list.rows.map(row);
  const classes = new Set<string>();
  let isOpen = list.isOpen ?? false;
  const select = {
    options: rows,
    selectedOptions: [rows[list.chosen]],
    offsetWidth: 204,
    getBoundingClientRect: () => ({ top: 100, left: 100 }),
    matches: () => isOpen,
    classList: { toggle: (name: string, on: boolean) => (on ? classes.add(name) : classes.delete(name)) },
  };
  const frames: (() => void)[] = [];
  Object.assign(globalThis, {
    requestAnimationFrame: (run: () => void) => frames.push(run),
    getComputedStyle: () => ({ width: `${list.width ?? 204}px` }),
    document: { activeElement: list.focused === undefined ? null : rows[list.focused] },
  });
  noteListShape(select as unknown as HTMLSelectElement);
  isOpen = true; // the browser opens the list after the event
  while (frames.length) frames.shift()?.();
  return [...classes].sort();
}

const BELOW = { top: 140, left: 101 };
const ABOVE = { top: 40, left: 101 };
const SCROLLED_AWAY = { top: -190, left: 101 };

test('a list above its box is noted as opened upwards', () => {
  assert.deepEqual(open({ rows: [ABOVE], chosen: 0 }), ['is-open-up']);
  assert.deepEqual(open({ rows: [BELOW], chosen: 0 }), []);
});

test('the side is read from the focused or chosen row, not from a first row scrolled out of the list', () => {
  assert.deepEqual(open({ rows: [SCROLLED_AWAY, BELOW], chosen: 1 }), []);
  assert.deepEqual(open({ rows: [SCROLLED_AWAY, SCROLLED_AWAY, BELOW], chosen: 1, focused: 2 }), []);
});

test('an open list keeps what was noted when it opened', () => {
  assert.deepEqual(open({ rows: [ABOVE], chosen: 0, isOpen: true }), []);
});

test('the width of the list decides whether it is wider, whatever its scrollbar takes from the rows', () => {
  assert.deepEqual(open({ rows: [BELOW], chosen: 0, width: 221 }), ['is-list-wider']);
  assert.deepEqual(open({ rows: [BELOW], chosen: 0, width: 204.4 }), []);
});

test('a list that starts left of its box is noted as such', () => {
  assert.deepEqual(open({ rows: [{ top: 140, left: 84 }], chosen: 0, width: 221 }), ['is-list-left', 'is-list-wider']);
});
