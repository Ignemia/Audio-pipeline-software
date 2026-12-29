// The app saved new settings, but its sound could not take all of them: an error answer that carries the
// settings, or a good one with warnings.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';

const { connection } = await import('../src/workstation/connection.ts');
const { nodeStates, ui } = await import('../src/workstation/wsState.ts');
const { profileStore } = await import('../src/workstation/profileList.ts');
const { applyProfile } = await import('../src/workstation/profilesStore.ts');
const { resetAllSettings } = await import('../src/workstation/settingsReset.ts');
const { onSelectProfile } = await import('../src/workstation/settingsEdit.ts');
const { saveSettings } = await import('../src/workstation/settingsApply.ts');
const { enterSettings } = await import('../src/workstation/settingsSession.ts');
const { importSettingsFile } = await import('../src/workstation/wsSettingsTransfer.ts');

const FACTORY = { nodes: { gate: { params: { thresh: -48 }, mode: 'basic' } } };
const NOT_LIVE = 'The settings were saved, but the sound does not use all of them yet.';

beforeEach(() => {
  resetPage();
  connection.online = true;
  nodeStates.gate.thresh = -20;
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

test('a setup that is saved but not heard is not called unsaved, and stays on the page', async () => {
  const settings = { ...FACTORY, global: { usage_profile: 'far_quiet' } };
  answers['POST /api/profiles/apply'] = { isRefused: true, message: 'The sound is busy.', data: { settings, hydration: null } };
  enterSettings();
  onSelectProfile('far_quiet');
  saveSettings();
  await settle();
  assert.equal(nodeStates.gate.thresh, -48);
  assert.equal(profileStore.current, 'far_quiet');
  assert.equal(ui.toast.message, `${NOT_LIVE} The sound is busy.`);
});

const HYDRATION = { buffer_size: 128, warnings: ['The new microphone could not be opened'] };
const SAVES: Record<string, () => Promise<unknown>> = {
  'POST /api/settings/reset': () => resetAllSettings(),
  'POST /api/profiles/apply': () => applyProfile('streaming', false),
  'POST /api/settings/import': () => importSettingsFile({ size: 2, text: async () => '{}' } as unknown as File),
};

for (const [address, save] of Object.entries(SAVES)) {
  test(`${address} with a warning shows it in place of the success message`, async () => {
    answers[address] = { data: { settings: FACTORY, hydration: HYDRATION, warning: 'No speakers were found' } };
    await save();
    await settle();
    assert.equal(nodeStates.gate.thresh, -48, 'the saved values stay on the page');
    assert.equal(ui.toast.message, `${NOT_LIVE} The new microphone could not be opened. No speakers were found`);
    assert.equal(ui.toast.variant, 'error');
  });

  test(`${address} without a warning says that it worked`, async () => {
    answers[address] = { data: { settings: FACTORY, hydration: { buffer_size: 128, warnings: [] } } };
    await save();
    await settle();
    assert.equal(ui.toast.variant, 'success');
  });
}

test('a profile that is saved but not heard shows its values and says why', async () => {
  answers['POST /api/profiles/apply'] = { isRefused: true, message: 'The sound is busy.', data: { settings: FACTORY, hydration: null } };
  assert.equal(await applyProfile('streaming', false), false);
  assert.equal(nodeStates.gate.thresh, -48);
  assert.equal(ui.toast.message, `${NOT_LIVE} The sound is busy.`);
});
