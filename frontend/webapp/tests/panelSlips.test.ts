// node --test cannot load a component, so these two rules are checked in the sources.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import './appHarness.ts';

const { createDefaultNodeStates } = await import('../src/constants/pipelineDefaults.ts');

function source(path: string): string {
  return readFileSync(new URL(path, import.meta.url), 'utf8').replaceAll('\r\n', '\n');
}

test('only the main mouse button grabs something on the equalizer canvas', () => {
  const onDown = source('../src/components/panels/EqCanvas.vue').match(/^function onDown\([\s\S]*?^}/m)?.[0] ?? '';
  assert.match(onDown, /if \(e\.button !== 0\) return;/);
});

test('the manual delay slider falls back to the default delay', () => {
  const call = source('../src/components/panels/PanelAec.vue').match(/^const manualDelaySlider [\s\S]*?\)\);$/m)?.[0] ?? '';
  const fallback = Number(call.match(/\},\s*(\d+),\s*formatMs/)?.[1]);
  assert.equal(fallback, createDefaultNodeStates().aec.manualDelayMs);
});

test('the gate card draws the stored close threshold in both modes', () => {
  const calc = source('../src/components/panels/GateLiveCard.vue').match(/^const closeEffDb [\s\S]*?\)\);$/m)?.[0] ?? '';
  assert.match(calc, /nodeState\.closeThresh/);
  assert.doesNotMatch(calc, /adv|HYSTERESIS/);
});
