// node --test cannot load a component, so the rule of the wire drag is checked in its source.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const canvas = readFileSync(new URL('../src/components/PipelineCanvas.vue', import.meta.url), 'utf8').replaceAll('\r\n', '\n');
const startWire = canvas.match(/^function startWire\([\s\S]*?^}/m)?.[0] ?? '';

test('a wire that is dragged ends a connection that was started by a click', () => {
  const move = startWire.match(/onMove: [\s\S]*?onDrop:/)?.[0] ?? '';
  assert.match(move, /if \(hasMoved && clickConnect\.value\) \{\s*cancelClickConnect\(\);/);
});
