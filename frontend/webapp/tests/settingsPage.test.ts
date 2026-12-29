// The Settings page as the user has it: what is chosen on it, OK, Cancel and the tabs of a small window.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { answers, requests, resetPage, samples, sentTo, settle, writes } from './appHarness.ts';
import { mountComponent, type PageNode } from './mountComponent.ts';

const { default: RaSettingsPage } = await import('../src/components/RaSettingsPage.vue');
const { audioDevices } = await import('../src/workstation/audioDevices.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { hardwareStore } = await import('../src/workstation/hardwareStore.ts');
const { discardSettings, enterSettings } = await import('../src/workstation/settingsSession.ts');
const { profileStore } = await import('../src/workstation/profileList.ts');
const { settingsDraft } = await import('../src/workstation/settingsEdit.ts');
const { loadOutputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { activeTab } = await import('../src/workstation/useAppTab.ts');
const { globalState, ui, windowSize } = await import('../src/workstation/wsState.ts');
const { SETTINGS_SECTIONS } = await import('../src/constants/settingsLayout.ts');

const MICS = [{ name: 'Old mic', index: 1, host_api: 'WASAPI' }, { name: 'New mic', index: 2, host_api: 'WASAPI' }];
const OUTPUTS = [{ index: 3, name: 'Desk speakers', is_virtual: false, virtual_source: null }];

const SETUPS = [
  { id: 'far_quiet', title: 'Microphone further away, quiet room', text: 'Lifts your voice.', asks_for_earbuds: false },
  { id: 'calls', title: 'Calls', text: 'Gentle.', asks_for_earbuds: true },
];

const button = (page: PageNode, text: string): PageNode => page.findAll('button').find((one) => one.textContent === text) as PageNode;

/** Pick the entry with this text in a list. */
async function pick(page: PageNode, selector: string, text: string): Promise<void> {
  const select = page.find(selector);
  const wanted = select.options.find((option) => option.textContent === text);
  assert.ok(wanted, `${text} is not in the list`);
  for (const option of select.options) option.selected = option === wanted;
  // A list with v-model reads its entries, any other one reads the value of the event.
  select.fire('change', { target: { value: wanted.attrs.value } });
  await nextTick();
}

/** Press OK and return what was sent for the global settings. */
async function pressOk(page: PageNode): Promise<Record<string, unknown>[]> {
  requests.length = 0;
  button(page, 'OK').fire('click');
  await settle();
  return sentTo('PUT /api/global');
}

let page: PageNode;
let unmount = (): void => {};

beforeEach(async () => {
  unmount();
  discardSettings();
  await settle();
  resetPage();
  connection.online = true;
  hardwareStore.report = null;
  Object.assign(windowSize, { width: 1200, height: 800 });
  Object.assign(audioDevices, { inputDevices: MICS });
  Object.assign(globalState, { mic: 'Old mic', phones: '' });
  answers['GET /api/hardware'] = { isRefused: true }; // an older app
  answers['GET /api/devices'] = { data: { inputs: MICS, outputs: OUTPUTS } };
  answers['GET /api/output-routing'] = { data: samples['GET /api/output-routing'].data };
  answers['GET /api/profiles'] = { data: { profiles: SETUPS, current: '' } };
  await loadOutputRouting();
  ({ page, unmount } = mountComponent(RaSettingsPage));
  enterSettings();
  await settle();
});

test('each choice waits in the page and is sent with OK', async () => {
  requests.length = 0;
  button(page, 'Advanced').fire('click');
  await pick(page, '#ra-cfg-mic', '[WASAPI] New mic');
  page.find('.ra-buffer__ticks').findAll('button').find((tick) => tick.textContent === '512')?.fire('click');
  page.find('#ra-chk-game-warning').fire('change', { target: { checked: false } });
  await nextTick();
  assert.deepEqual(writes(), [], 'nothing is sent before OK');
  assert.deepEqual([globalState.appMode, globalState.mic, globalState.buffer], ['basic', 'Old mic', '128']);
  assert.match(page.find('.ra-buffer__badge').textContent, /^512 samples/);
  const sent = await pressOk(page);
  assert.deepEqual(Object.assign({}, ...sent), {
    app_mode: 'adv', mic: 'New mic', input_device_index: 2, buffer: 512, phones: '',
    game_warning: false,
  });
  assert.deepEqual([globalState.appMode, globalState.mic, globalState.buffer], ['adv', 'New mic', '512']);
  assert.equal(activeTab.value, 'graph');
});

test('what OK does with the level of all filters is said only while the level is a new one', async () => {
  const notices = (): string[] => page.findAll('.ra-settings__notice').map((notice) => notice.textContent.trim());
  for (const [saved, chosen, savedName, chosenName] of [['basic', 'adv', 'Basic', 'Advanced'], ['adv', 'basic', 'Advanced', 'Basic']] as const) {
    Object.assign(globalState, { appMode: saved });
    Object.assign(settingsDraft, { mode: saved });
    await nextTick();
    assert.deepEqual(notices(), [], `${savedName} is saved`);
    button(page, chosenName).fire('click');
    await nextTick();
    assert.equal(settingsDraft.mode, chosen);
    assert.equal(notices().length, 1);
    assert.match(notices()[0], new RegExp(`sets all filters to ${chosenName} mode.*back to ${savedName}`));
    button(page, savedName).fire('click');
    await nextTick();
    assert.deepEqual(notices(), [], `back to ${savedName}`);
  }
});

test('the slider picks the block sizes in their order', async () => {
  page.find('#ra-cfg-buffer').fire('input', { target: { value: page.find('#ra-cfg-buffer').attr('max') } });
  await nextTick();
  const last = page.find('.ra-buffer__ticks').findAll('button').at(-1) as PageNode;
  assert.equal(settingsDraft.buffer, last.textContent);
  assert.ok(last.matches('.is-active'));
  const pressed = page.find('.ra-buffer__ticks').findAll('button').filter((tick) => tick.attr('aria-pressed') === 'true');
  assert.deepEqual(pressed.map((tick) => tick.textContent), [last.textContent]);
});

test('an output of the app plays the monitor after OK', async () => {
  await pick(page, '#ra-cfg-phones', 'Desk speakers');
  assert.deepEqual({ ...settingsDraft.monitorChoice }, { target: 'hardware', device: 'Desk speakers' });
  answers['PUT /api/output-routing'] = {
    data: { ...samples['GET /api/output-routing'].data, monitor_output_target: 'hardware', monitor_device_name: 'Desk speakers' },
  };
  const sent = await pressOk(page);
  assert.deepEqual(sentTo('PUT /api/output-routing'), [{ monitor_output_target: 'hardware', monitor_device_name: 'Desk speakers' }]);
  assert.equal(sent.at(-1)?.phones, 'Desk speakers');
});

const SETUP_LIST = '#ra-settings-profile-select';
const SETUP_TEXT = '#ra-settings-profile-text';
const EARBUDS = '#ra-chk-settings-earbuds';
const APPLY = 'POST /api/profiles/apply';

test('the list has every setup of the app and Custom, which is shown until one is in use', async () => {
  assert.deepEqual(page.find(SETUP_LIST).options.map((option) => option.textContent), [...SETUPS.map(({ title }) => title), 'Custom']);
  for (const [current, shown] of [['', 'Your own settings.'], ['skipped', 'Your own settings.'], ['calls', 'Gentle.']]) {
    profileStore.current = current;
    await nextTick();
    assert.ok(page.find(SETUP_TEXT).textContent.startsWith(shown), current);
  }
});

test('a setup is described, waits for OK and is asked for once, after the other settings', async () => {
  await pick(page, SETUP_LIST, SETUPS[0].title);
  assert.equal(page.find(SETUP_TEXT).textContent, SETUPS[0].text);
  assert.equal(page.findAll(EARBUDS).length, 0, 'this one asks nothing');
  assert.deepEqual(writes(), [], 'nothing is sent before OK');
  answers[APPLY] = { data: { settings: { global: { usage_profile: 'far_quiet' } } } };
  await pressOk(page);
  assert.deepEqual(writes().map(({ path }) => path), ['/api/global', '/api/profiles/apply']);
  assert.deepEqual(sentTo(APPLY), [{ profile: 'far_quiet', earbuds: false }]);
});

test('a setup that asks about earbuds takes the answer along', async () => {
  await pick(page, SETUP_LIST, SETUPS[1].title);
  settingsDraft.earbuds = true;
  assert.equal(page.findAll(EARBUDS).length, 1);
  await pressOk(page);
  assert.deepEqual(sentTo(APPLY), [{ profile: 'calls', earbuds: true }]);
});

test('back to the setup in use is no change, and Custom only notes the answer', async () => {
  profileStore.current = 'calls';
  await pick(page, SETUP_LIST, SETUPS[0].title);
  await pick(page, SETUP_LIST, SETUPS[1].title);
  assert.equal(settingsDraft.profile, null);
  await pick(page, SETUP_LIST, 'Custom');
  await pressOk(page);
  assert.deepEqual(sentTo(APPLY), [{ profile: 'skipped' }]);
  assert.equal(profileStore.current, 'skipped');
  assert.equal(ui.toast.message, 'Settings saved');
});

test('Cancel sends nothing and forgets the choices', async () => {
  button(page, 'Advanced').fire('click');
  await pick(page, '#ra-cfg-mic', '[WASAPI] New mic');
  requests.length = 0;
  button(page, 'Cancel').fire('click');
  await settle();
  assert.deepEqual(writes(), []);
  assert.deepEqual([settingsDraft.mode, settingsDraft.mic, globalState.mic], ['basic', 'Old mic', 'Old mic']);
  assert.equal(activeTab.value, 'graph');
});

test('OK is off while no settings are open', async () => {
  assert.equal(button(page, 'OK').disabled, false);
  ui.hasSettingsDraft = false;
  await nextTick();
  assert.equal(button(page, 'OK').disabled, true);
});

/** The parts of the page that are on the screen. */
const shownParts = (): string[] => ['preset', 'devices', 'buffer', 'note', 'storage', 'computer']
  .filter((part) => page.findAll(`#ra-settings-panel-${part}`)[0]?.isShown);

test('a small window shows one section at a time, a large one all of them', async () => {
  assert.equal(page.findAll('[role="tablist"]').length, 0);
  assert.deepEqual(shownParts(), ['preset', 'devices', 'buffer', 'note', 'storage']);
  Object.assign(windowSize, { width: 1200, height: 700 });
  await nextTick();
  assert.deepEqual(shownParts(), ['preset'], 'wide enough, but too low');
  Object.assign(windowSize, { width: 720, height: 480 });
  await nextTick();
  const tabs = page.find('[role="tablist"]').findAll('[role="tab"]');
  assert.deepEqual(tabs.map((tab) => tab.textContent), SETTINGS_SECTIONS.filter(({ id }) => id !== 'computer').map(({ label }) => label));
  const seen: string[][] = [];
  for (const tab of tabs) {
    tab.fire('click');
    await nextTick();
    seen.push(shownParts());
    const panels = page.findAll('[role="tabpanel"]').filter((panel) => panel.isShown);
    assert.ok(panels.every((panel) => panel.attr('aria-labelledby') === tab.attr('id')), tab.textContent);
  }
  assert.deepEqual(seen, [['preset'], ['devices'], ['buffer'], ['note', 'storage']]);
});

test('the parts of the PC are behind their button, once the app knows them', async () => {
  assert.equal(page.findAll('#ra-btn-your-pc').length, 0);
  hardwareStore.report = structuredClone(samples['GET /api/hardware'].data) as unknown as typeof hardwareStore.report;
  await nextTick();
  page.find('#ra-btn-your-pc').fire('click');
  await nextTick();
  assert.deepEqual(shownParts(), ['computer']);
});
