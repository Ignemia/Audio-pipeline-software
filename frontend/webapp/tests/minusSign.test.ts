import assert from 'node:assert/strict';
import { test } from 'node:test';
import { lufsText } from '../src/workstation/liveTelemetry.ts';
import { MINUS_SIGN, withMinusSign } from '../src/workstation/minusSign.ts';

test('a negative number gets the minus sign U+2212', () => {
  assert.equal(MINUS_SIGN, '−');
  assert.equal(withMinusSign('-31.1'), '−31.1');
  assert.equal(withMinusSign('+2.0 dB · Cap -0.5'), '+2.0 dB · Cap −0.5');
  assert.equal(withMinusSign('(-12 dB) ~-3'), '(−12 dB) ~−3');
});

test('hyphens in names and ranges stay', () => {
  for (const text of ['2-IN · 1-OUT', 'DPDFNet-8', '10-BAND', 'AUTO-BYPASS', 'INZONE H9 II - Chat', '5-10 cm']) {
    assert.equal(withMinusSign(text), text);
  }
});

test('the momentary loudness is written with the minus sign', () => {
  assert.equal(lufsText(-39.3), `${MINUS_SIGN}39.3 LUFS`);
});
