// Unsaved settings survive a tab change; everything the user did not touch is read again.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { gameWarningEdit, keepEdits, shownGameWarning, type SettingsDraft } from '../src/workstation/settingsDraft.ts';

const FIRST: SettingsDraft = {
  mode: 'basic', overarching: 'close_balanced', presetChanged: false, mic: 'Old mic', micSystem: '',
  monitorChoice: { target: 'browser', device: 'Speakers' }, buffer: '128', bufferAutoMatched: false, bufferAutoNote: '', gameWarning: null,
};
const LATER: SettingsDraft = { ...FIRST, overarching: 'custom', mic: 'New mic', monitorChoice: { target: 'browser', device: 'Headset' }, buffer: '256' };

test('a page left without edits shows the values in use now', () => {
  assert.deepEqual(keepEdits({ ...FIRST }, FIRST, LATER), LATER);
});

test('only what the user edited survives', () => {
  const merged = keepEdits({ ...FIRST, mode: 'adv', buffer: '512' }, FIRST, LATER);
  assert.deepEqual(merged, { ...LATER, mode: 'adv', buffer: '512' });
});

test('a monitor choice equal in content is no edit', () => {
  const edited = { ...FIRST, monitorChoice: { ...FIRST.monitorChoice } };
  assert.deepEqual(keepEdits(edited, FIRST, LATER), LATER);
});

test('a chosen preset stays chosen', () => {
  const merged = keepEdits({ ...FIRST, overarching: 'far_quiet', presetChanged: true }, FIRST, LATER);
  assert.equal(merged.overarching, 'far_quiet');
  assert.equal(merged.presetChanged, true);
});

test('the buffer matched to a chosen microphone stays with it', () => {
  const edited = { ...FIRST, mic: 'USB mic', bufferAutoMatched: true, bufferAutoNote: 'Auto-matched' };
  const merged = keepEdits(edited, FIRST, LATER);
  assert.deepEqual([merged.mic, merged.buffer, merged.bufferAutoNote], ['USB mic', '128', 'Auto-matched']);
});

test('the game warning tick waits, and a hotkey change shows until the user edits it', () => {
  assert.equal(shownGameWarning(null, false), false);
  assert.equal(shownGameWarning(true, false), true);
  assert.equal(gameWarningEdit(false, true), false);
  assert.equal(gameWarningEdit(true, true), null);
  assert.equal(keepEdits({ ...FIRST, gameWarning: false }, FIRST, LATER).gameWarning, false);
});
