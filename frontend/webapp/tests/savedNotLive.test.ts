// The app saved new settings, but its sound could not take them: an error answer that carries the settings.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { globalState, nodeStates, ui } = await import('../src/workstation/wsState.ts');
const { resetAllSettings } = await import('../src/workstation/settingsReset.ts');
const { onSelectGlobalOverarching } = await import('../src/workstation/settingsEdit.ts');
const { enterSettings, saveSettings } = await import('../src/workstation/settingsSession.ts');

const FACTORY = { nodes: { gate: { params: { thresh: -48 }, mode: 'basic' } } };
const NOT_LIVE = 'The settings were saved, but the sound does not use all of them yet.';

beforeEach(() => {
  resetPage();
  connection.online = true;
  nodeStates.gate.thresh = -20;
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
});

test('a reset that is saved but not heard shows the factory values and says why', async () => {
  const hydration = { nodes_applied: false, warnings: ['The engine is busy', 'No microphone'] };
  answers['POST /api/settings/reset'] = { isRefused: true, data: { settings: FACTORY, hydration } };
  assert.equal(await resetAllSettings(), false);
  await settle();
  assert.equal(nodeStates.gate.thresh, -48, 'the next OK must not write the old value back');
  assert.deepEqual([ui.toast.message, ui.toast.variant], [`${NOT_LIVE} The engine is busy. No microphone`, 'error']);
});

test('a reset that saved nothing keeps the values of the page', async () => {
  answers['POST /api/settings/reset'] = { isRefused: true, message: 'The disk is full.' };
  assert.equal(await resetAllSettings(), false);
  assert.equal(nodeStates.gate.thresh, -20);
  assert.equal(ui.toast.message, 'The settings were not reset. The disk is full.');
});

test('a preset that is saved but not heard is not called unsaved, and stays on the page', async () => {
  answers['PUT /api/settings'] = { isRefused: true, message: 'The sound is busy.', data: { settings: {}, hydration: null } };
  enterSettings();
  onSelectGlobalOverarching('far_quiet');
  saveSettings();
  await settle();
  assert.equal(nodeStates.gate.thresh, -48);
  assert.equal(globalState.activeOverarching, 'far_quiet');
  assert.equal(ui.toast.message, `${NOT_LIVE} The sound is busy.`);
});
