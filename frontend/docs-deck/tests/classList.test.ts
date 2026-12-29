// A class is found by what it does, and the list is grouped by the area of the app.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { groupByLayer, matchesClass } = await import('../src/components/classList.ts');

const cls = (name: string, module: string, doc: string, ...methods: string[]) => ({
  id: name,
  name,
  module,
  file: '',
  line: 1,
  doc,
  bases: [],
  methods: methods.map((method) => ({ name: method, signature: '()', doc: '' })),
});
const entry = (module: string, layer: string, column: number) => ({ module, layer, column, inputs: [], class_ids: [], class_count: 0 });

test('the description and the function names are searched as well', () => {
  const mic = cls('CaptureSource', 'src.audio', 'Reads the microphone.', 'm_cancel_echo');
  assert.equal(matchesClass(mic, 'Microphone'), true);
  assert.equal(matchesClass(mic, 'echo'), true);
  assert.equal(matchesClass(mic, 'limiter'), false);
});

test('areas stand in the order of the module map and their classes by name', () => {
  const groups = groupByLayer(
    [cls('Zed', 'src.audio', ''), cls('Node', 'src.dsp_core', ''), cls('Amp', 'src.audio', '')],
    [entry('src.audio', 'Audio', 8), entry('src.dsp_core', 'DSP Contracts', 1)]
  );
  assert.deepEqual(
    groups.map((group) => [group.layer, group.classes.map((item) => item.name)]),
    [
      ['DSP Contracts', ['Node']],
      ['Audio', ['Amp', 'Zed']],
    ]
  );
});
