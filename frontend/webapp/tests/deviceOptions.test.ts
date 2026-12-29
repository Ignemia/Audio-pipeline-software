// A saved device that the app does not list stays in its list, marked as missing.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { withSavedDevice } from '../src/workstation/deviceOptions.ts';

const listed = [{ value: '', label: 'None' }, { value: 'Cable', label: 'Cable' }];

test('a saved device that is not listed is added at the end and says why', () => {
  assert.deepEqual(withSavedDevice(listed, 'Headset').at(-1), { value: 'Headset', label: 'Headset (not connected)' });
  assert.equal(withSavedDevice(listed, 'Headset', 'names hidden').at(-1)?.label, 'Headset (names hidden)');
});

test('a listed device, the default and no device add nothing', () => {
  assert.equal(withSavedDevice(listed, 'Cable'), listed);
  assert.equal(withSavedDevice(listed, ''), listed);
});

test('a choice is compared by its device name', () => {
  const choices = [{ value: { target: 'hardware', device: 'Speakers' }, label: 'Speakers' }];
  assert.equal(withSavedDevice(choices, { target: 'hardware', device: 'Speakers' }), choices);
  assert.equal(withSavedDevice(choices, { target: 'hardware', device: 'Phones' }).length, 2);
});
