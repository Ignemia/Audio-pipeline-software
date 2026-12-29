import assert from 'node:assert/strict';
import { test } from 'node:test';
import { lufsText } from '../src/workstation/liveTelemetry.ts';
import { MINUS_SIGN, numberText, withMinusSign } from '../src/workstation/minusSign.ts';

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

test('a number is written with its decimals, unit and sign', () => {
  assert.equal(numberText(-3), `${MINUS_SIGN}3.0`);
  assert.equal(numberText(2.5, { unit: 'dB', signed: true }), '+2.5 dB');
  assert.equal(numberText(0, { digits: 2, unit: 'dB', signed: true }), '0.00 dB');
  assert.equal(numberText(-12.34, { digits: 0, unit: 'dBFS' }), `${MINUS_SIGN}12 dBFS`);
  assert.equal(numberText(-0.01, { unit: 'dB' }), '0.0 dB');
});
