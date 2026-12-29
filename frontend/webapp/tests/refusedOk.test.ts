// OK in a node dialog or in Settings that the app refuses or never answers: the page says why.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, REFUSAL, resetPage, sentTo, settle } from './appHarness.ts';

const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { globalState, popup, ui } = await import('../src/workstation/wsState.ts');
const { discardSettings, enterSettings, saveSettings } = await import('../src/workstation/settingsSession.ts');
const { onSelectGlobalMic, onSelectGlobalOverarching, settingsDraft } = await import('../src/workstation/settingsEdit.ts');
const { applyNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');

const NO_ANSWER = 'The app does not answer. Your change was not saved.';

/** Every OK: what is pressed, the request that carries the change, and how a refusal is told. */
const OKS: Array<{ name: string; request: string; told: string; press: () => void }> = [
  {
    name: 'a node dialog',
    request: 'PUT /api/nodes/gate',
    told: `Noise Gate was not changed. ${REFUSAL}`,
    press: () => {
      openNodePopup('gate');
      popup.tempState!.thresh = -33;
      applyNodePopup();
    },
  },
  {
    name: 'the microphone dialog',
    request: 'PUT /api/global',
    told: `The setting was not saved. ${REFUSAL}`,
    press: () => {
      openNodePopup('input');
      popup.tempState!.dev = 'New mic';
      applyNodePopup();
    },
  },
  {
    name: 'Settings',
    request: 'PUT /api/global',
    told: `The setting was not saved. ${REFUSAL}`,
    press: () => {
      enterSettings();
      onSelectGlobalMic('New mic');
      saveSettings();
    },
  },
  {
    name: 'Settings with a preset',
    request: 'PUT /api/settings',
    told: `The settings were not saved. ${REFUSAL}`,
    press: () => {
      enterSettings();
      onSelectGlobalOverarching('far_quiet');
      saveSettings();
    },
  },
];

beforeEach(async () => {
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  audioDevices.inputDevices = [{ name: 'Old mic', index: 1 }, { name: 'New mic', index: 2 }];
  Object.assign(ui.toast, { visible: false, message: '', variant: 'plain' });
});

for (const { name, request, told, press } of OKS) {
  test(`OK in ${name} that the app refuses tells its reason`, async () => {
    answers[request] = { isRefused: true };
    press();
    await settle();
    assert.equal(sentTo(request).length, 1);
    assert.deepEqual([ui.toast.visible, ui.toast.message, ui.toast.variant], [true, told, 'error']);
  });

  test(`OK in ${name} that gets no answer says that nothing was saved`, async () => {
    answers[request] = { isLost: true };
    press();
    await settle();
    assert.equal(sentTo(request).length, 1);
    assert.deepEqual([ui.toast.visible, ui.toast.message, ui.toast.variant], [true, NO_ANSWER, 'error']);
  });
}

for (const [preset, saved] of [[false, 'PUT /api/global'], [true, 'PUT /api/settings']] as const) {
  test(`OK whose monitor device the app refuses keeps the old one and says so${preset ? ', also with a preset' : ''}`, async () => {
    globalState.phones = 'Headphones';
    answers['PUT /api/output-routing'] = { isRefused: true };
    enterSettings();
    settingsDraft.monitorChoice = { target: 'hardware', device: 'Speakers' };
    if (preset) onSelectGlobalOverarching('far_quiet');
    saveSettings();
    await settle();
    assert.equal(sentTo(saved).length, 1);
    assert.equal(globalState.phones, 'Headphones');
    assert.match(ui.toast.message, /^The settings were saved, but the monitor stays where it was\./);
    assert.equal(ui.toast.variant, 'error');
  });
}
