import assert from 'node:assert/strict';
import { test } from 'node:test';
import { splitChipLabel } from '../src/workstation/chipLabel.ts';

test('the brackets at the end of a label are its detail', () => {
  assert.deepEqual(splitChipLabel('Clean Room (-40 dB)'), { name: 'Clean Room', detail: '-40 dB' });
  assert.deepEqual(splitChipLabel('Fast (Gaming / Screams)'), { name: 'Fast', detail: 'Gaming / Screams' });
  assert.deepEqual(splitChipLabel('Loud (A) (-14 LUFS)'), { name: 'Loud (A)', detail: '-14 LUFS' });
});

test('a label without brackets at the end is all name', () => {
  for (const text of ['Off', '-1.0 dBFS', 'Peak (fast) mode', '']) {
    assert.deepEqual(splitChipLabel(text), { name: text, detail: '' });
  }
});
