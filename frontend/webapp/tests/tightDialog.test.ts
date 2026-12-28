// A node dialog gets the small window's tight spacing already in a fairly low window; the rest of the app does not.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { windowSize } = await import('../src/workstation/wsState.ts');
const { isCompact, isTightDialog } = await import('../src/workstation/windowLayout.ts');

/** The two layout flags of a window of this size. */
function flags(width: number, height: number): [boolean, boolean] {
  Object.assign(windowSize, { width, height });
  return [isCompact.value, isTightDialog.value];
}

test('the dialog is tight below 740 px of height and in every small window', () => {
  assert.deepEqual(flags(1200, 800), [false, false]);
  assert.deepEqual(flags(1200, 740), [false, false]);
  assert.deepEqual(flags(1200, 739), [false, true]);
  assert.deepEqual(flags(1200, 580), [false, true]);
  assert.deepEqual(flags(720, 480), [true, true]);
  assert.deepEqual(flags(900, 800), [true, true]);
});

test('the dialog overlay takes the tight spacing by itself', () => {
  const read = (path: string): string => readFileSync(new URL(path, import.meta.url), 'utf8');
  assert.match(read('../src/components/NodeModal.vue'), /'is-compact': isTightDialog/);
  assert.match(read('../src/styles/sv-9-node-dialogs-compact.styl'), /\.ra-node-overlay\.is-compact/);
});
