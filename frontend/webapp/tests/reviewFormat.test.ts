// The texts of the Compare view.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { formatCreated, formatTime, micNameOf } from '../src/review/reviewFormat.ts';
import { deviceText, formatSampleRate } from '../src/workstation/deviceText.ts';

test('a time never shows 60 seconds', () => {
  assert.equal(formatTime(4.84), '0:04.84');
  assert.equal(formatTime(59.999), '1:00.00');
  assert.equal(formatTime(75.5), '1:15.50');
  assert.equal(formatTime(-5), '0:00.00');
  assert.equal(formatTime(Number.NaN), '0:00.00');
  assert.equal(formatTime(Number.POSITIVE_INFINITY), '0:00.00');
  assert.equal(formatTime(Number.NEGATIVE_INFINITY), '0:00.00');
});

test('recent takes say today and yesterday', () => {
  const now = new Date(2026, 2, 1, 0, 30);
  assert.match(formatCreated(new Date(2026, 2, 1, 0, 10).toISOString(), now), /^Today /);
  assert.match(formatCreated(new Date(2026, 1, 28, 23, 50).toISOString(), now), /^Yesterday /);
  assert.doesNotMatch(formatCreated(new Date(2026, 1, 27, 23, 50).toISOString(), now), /day /);
  assert.equal(formatCreated(undefined, now), '');
});

test('the microphone comes from the take, else from its saved settings', () => {
  assert.equal(micNameOf({ recording_id: 'a', input_device_name: 'USB mic' }), 'USB mic');
  assert.equal(micNameOf({ recording_id: 'a', node_params_snapshot: { input: { params: { dev: 'Line' } } } }), 'Line');
  assert.equal(micNameOf({ recording_id: 'a' }), '');
});

test('a device is shown with its rate only when that is known', () => {
  assert.equal(deviceText('Headset', 44100, true), 'Headset (44.1 kHz) ★');
  assert.equal(deviceText('Headset', 0, false), 'Headset');
});

test('a sample rate is shown in kHz', () => {
  assert.equal(formatSampleRate(48000), '48 kHz');
  assert.equal(formatSampleRate(44100), '44.1 kHz');
  assert.equal(formatSampleRate(undefined), '48 kHz');
});
