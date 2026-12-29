// The short text of a node in the settings of a take.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';

const { snapshotDetails, snapshotText } = await import('../src/review/reviewSnapshot.ts');

test('a node shows its two main values with units', () => {
  assert.equal(snapshotText('input', { params: { trim: 0, dev: 'Line' } }), 'Gain 0.0 dB');
  assert.match(snapshotText('gate', { params: { thresh: -40.3, release: 90 } }), /^.40\.3 dB · 90 ms$/);
  assert.equal(snapshotText('hpf', { params: { cutoff: 85, slope: '18 dB/oct' } }), '85 Hz · 18 dB/oct');
  assert.match(snapshotText('comp', { params: { thresh: -20, makeup: 2.5 } }), /^.20\.0 dB · \+2\.5 dB$/);
  assert.match(snapshotText('limiter', { params: { ceiling: -1, release: 75 } }), /^.1\.0 dBFS · 75 ms$/);
  assert.equal(snapshotText('speech_gate', { params: { backend: 'silero_onnx', lookaheadMs: 120 } }), 'Silero · 120 ms');
  assert.equal(snapshotText('aec', { params: { cancelSpeakerLoop: true, dereverbEnabled: false } }), 'Echo cancelling');
  assert.equal(snapshotText('eq', { params: { bandCount: 15, gains: [0, 0] } }), '15 bands · Flat');
  assert.equal(snapshotText('eq', { params: { bandCount: 10, gains: [3], outGain: 1 } }), '10 bands · Gain 1.0 dB');
  assert.equal(snapshotText('denoise', { params: { model: 'dpdfnet8', limit: 60 } }), 'DPDFNet-8 · Full');
});

test('the second input, its filter and the output name their card rows', () => {
  assert.equal(snapshotText('anc_input', { params: { trim: 3, dev: 'Line' } }), 'Trim +3.0 dB');
  assert.match(snapshotText('anc_filter', { params: { depthDb: -18 } }), /^.18\.0 dB$/);
  assert.match(snapshotText('output', { params: { gain: -2 } }), /^Gain .2\.0 dB$/);
});

test('a node that was off says so', () => {
  assert.equal(snapshotText('gate', { enabled: false, params: { thresh: -40 } }), 'Not active');
  assert.equal(snapshotText('gate', { params: { thresh: -40, bypassed: true } }), 'Not active');
});

test('an old take with missing values never shows undefined', () => {
  assert.match(snapshotText('gate', { params: { thresh: -48 } }), /^.48\.0 dB$/);
  assert.equal(snapshotText('gate', { params: {} }), 'Default passthrough');
  assert.equal(snapshotText('aec', {}), 'Default passthrough');
  assert.equal(snapshotText('anc_filter', { params: { trim: 0 } }), 'Default passthrough');
  assert.equal(snapshotText('unknown', { params: { a: 1 } }), 'Default passthrough');
});

test('the tooltip keeps the full list', () => {
  assert.equal(snapshotDetails({ params: { thresh: -48, gains: [1], mode: 'basic' } }), 'thresh: -48 · mode: basic');
});
