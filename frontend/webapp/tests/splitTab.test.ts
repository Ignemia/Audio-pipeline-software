// Speech Gate keeps its model card in Detection unless the window is small or the model is missing.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { splitTabOf } = await import('../src/constants/nodeSubTabs.ts');
const { dialogTabs } = await import('../src/workstation/subTabs.ts');
const { windowSize } = await import('../src/workstation/wsState.ts');

test('a tab is split off only for a small window or when the panel asks', () => {
  assert.equal(splitTabOf('speech_gate', false, false), undefined);
  assert.equal(splitTabOf('speech_gate', true, false)?.id, 'model');
  assert.equal(splitTabOf('speech_gate', false, true)?.id, 'model');
  assert.equal(splitTabOf('gate', true, true), undefined);
});

/** The tab ids of a Basic dialog with a live card, in a window of this height. */
function ids(type: 'speech_gate' | 'hpf', width: number, height: number, isCrowded = false, hasLiveCard = true): string[] {
  Object.assign(windowSize, { width, height });
  return dialogTabs({ type, mode: 'basic', hasLiveCard, isCrowded, isSplitAsked: false }).tabs.map((tab) => tab.id);
}

test('the live card is a tab in a low window or a full dialog, which splits no other tab', () => {
  assert.deepEqual(ids('speech_gate', 1200, 800), ['detection', 'timing']);
  assert.deepEqual(ids('speech_gate', 1200, 700), ['detection', 'timing', 'live']);
  assert.deepEqual(ids('speech_gate', 1200, 800, true), ['detection', 'timing', 'live']);
  assert.deepEqual(ids('speech_gate', 720, 480), ['detection', 'timing', 'model', 'live']);
  assert.deepEqual(ids('speech_gate', 1200, 700, false, false), ['detection', 'timing']);
});

test('a node without tabs of its own gets "Settings" beside "Live"', () => {
  assert.deepEqual(ids('hpf', 1200, 800), []);
  assert.deepEqual(ids('hpf', 1200, 700), ['main', 'live']);
});
