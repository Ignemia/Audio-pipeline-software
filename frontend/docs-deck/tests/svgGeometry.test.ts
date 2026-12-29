// The text of a step is broken into lines, and what does not fit is marked as missing.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { wrapText } = await import('../src/components/svgGeometry.ts');

test('a condition is broken between its parts and nothing is lost', () => {
  const text = 'if self.__m_state == GateState.OPEN and level < threshold';
  const lines = wrapText(text, 24, 3);
  assert.equal(lines.length, 3);
  assert.ok(lines.every((line) => line.length <= 24));
  assert.equal(lines.join('').replaceAll(' ', ''), text.replaceAll(' ', ''));
});

test('text beyond the last line ends in an ellipsis, also without a place to break', () => {
  const lines = wrapText('x'.repeat(100), 20, 3);
  assert.deepEqual(lines.map((line) => line.length), [20, 20, 20]);
  assert.ok(lines[2]!.endsWith('…'));
  assert.deepEqual(wrapText('short', 20, 3), ['short']);
});
