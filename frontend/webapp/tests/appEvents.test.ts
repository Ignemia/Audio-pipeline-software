// The keys, the pointer and the address as the whole app hears them: Escape, the window frame, the tabs; and toasts.
import assert from 'node:assert/strict';
import { test, type TestContext } from 'node:test';
import { nextTick } from 'vue';
import { resetPage, sentTo, settle, writes } from './appHarness.ts';
import { body, firePage, mountComponent, type PageNode } from './mountComponent.ts';

Object.assign(window, { matchMedia: () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }) });
/** A list that is open sends Escape from one of these. */
class PageOption {}
Object.assign(globalThis, { HTMLOptionElement: PageOption });

const { default: RaAppWorkstation } = await import('../src/RaAppWorkstation.vue');
const { connection } = await import('../src/workstation/connection.ts');
const { profileStore } = await import('../src/workstation/profilesStore.ts');
const { settingsDraft } = await import('../src/workstation/settingsEdit.ts');
const { showToast } = await import('../src/workstation/toast.ts');
const { activeTab } = await import('../src/workstation/useAppTab.ts');
const { outputRouting } = await import('../src/workstation/wsOutputRouting.ts');
const { openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { popup, ui, windowSize } = await import('../src/workstation/wsState.ts');

/** The address changes, as with a link or the back button. */
function goTo(hash: string): void {
  window.location.hash = hash;
  firePage(window, 'hashchange');
}

/** The whole app on the graph, connected and with nothing sent yet; it leaves with the test. */
async function openApp(context: TestContext): Promise<PageNode> {
  window.location.hash = '#graph';
  activeTab.value = 'graph';
  const { page, unmount } = mountComponent(RaAppWorkstation);
  context.after(unmount);
  await settle();
  resetPage();
  connection.online = true;
  return page;
}

/** One press of Escape, and what it leads to. */
async function pressEscape(target: object = body): Promise<void> {
  firePage(document, 'keydown', { key: 'Escape', target });
  await settle();
}

test('Escape closes what is on top, one thing with each press', async (context) => {
  await openApp(context);
  Object.assign(ui, { help: { key: 'gateThreshold', anchor: { left: 0, top: 0, bottom: 0 } }, delayListOpen: true, importReportOpen: true });
  Object.assign(profileStore, { open: true, busy: false, current: '' });
  outputRouting.addOpen = true;
  const stillOpen = (): boolean[] => [Boolean(ui.help), ui.delayListOpen, profileStore.open, outputRouting.addOpen, ui.importReportOpen];
  await pressEscape(new PageOption());
  assert.deepEqual(stillOpen(), [true, true, true, true, true], 'Escape in an open list only closes the list');
  for (const expected of [[false, true, true, true, true], [false, false, true, true, true]]) {
    await pressEscape();
    assert.deepEqual(stillOpen(), expected);
  }
  await pressEscape();
  assert.deepEqual(stillOpen(), [false, false, false, true, true]);
  assert.deepEqual(sentTo('POST /api/profiles/apply'), [{ profile: 'skipped' }], 'closing the question answers it');
  await pressEscape();
  assert.deepEqual(stillOpen(), [false, false, false, false, true]);
  await pressEscape();
  assert.deepEqual(stillOpen(), [false, false, false, false, false]);
});

test('Escape on the graph cancels the node dialog and puts its values back', async (context) => {
  await openApp(context);
  openNodePopup('gate');
  (popup.tempState as unknown as { thresh: number }).thresh = -20;
  await settle();
  resetPage();
  connection.online = true;
  await pressEscape();
  assert.equal(popup.nodeType, null);
  const sent = sentTo('PUT /api/nodes/gate').map((request) => (request.params as { thresh: number }).thresh);
  assert.deepEqual(sent, [-48], 'the value from before the dialog');
});

test('Escape discards the settings on their page, and nothing behind Stats', async (context) => {
  await openApp(context);
  goTo('#settings');
  await settle();
  assert.equal(ui.hasSettingsDraft, true);
  const inUse = settingsDraft.buffer;
  settingsDraft.buffer = '1024';
  resetPage();
  connection.online = true;
  await pressEscape();
  assert.deepEqual([ui.hasSettingsDraft, settingsDraft.buffer, window.location.hash], [false, inUse, '#graph']);
  assert.deepEqual(writes(), []);
  openNodePopup('gate');
  goTo('#stats');
  await pressEscape();
  assert.deepEqual([popup.nodeType, activeTab.value], ['gate', 'stats'], 'the dialog waits behind the view');
  popup.nodeType = null;
});

test('the view follows the address, also back', async (context) => {
  const page = await openApp(context);
  const current = (): string => page.find('[aria-current="page"]').textContent;
  for (const [hash, label] of [['#stats', 'Stats'], ['#graph', 'Graph view'], ['#nothing', 'Graph view']]) {
    goTo(hash);
    await nextTick();
    assert.equal(current(), label, hash);
  }
});

// Where the handle goes when the pointer moves 30 px right and 20 px down: width and height of the window.
const DRAGS: Array<[string, number, number]> = [
  ['t', 1200, 780], ['b', 1200, 820], ['l', 1170, 800], ['r', 1230, 800],
  ['tl', 1170, 780], ['tr', 1230, 780], ['bl', 1170, 820], ['br', 1230, 820],
];

test('a handle of the frame moves its own edges, and the size is saved on release', async (context) => {
  const page = await openApp(context);
  for (const [dir, width, height] of DRAGS) {
    Object.assign(windowSize, { width: 1200, height: 800 });
    resetPage();
    connection.online = true;
    page.find(`[data-dir="${dir}"]`).fire('mousedown', { clientX: 100, clientY: 100 });
    firePage(window, 'mousemove', { clientX: 130, clientY: 120 });
    await settle();
    assert.deepEqual([windowSize.width, windowSize.height, sentTo('PUT /api/layout').length], [width, height, 0], dir);
    firePage(window, 'mouseup');
    firePage(window, 'mousemove', { clientX: 200, clientY: 200 });
    await settle();
    assert.deepEqual(sentTo('PUT /api/layout'), [{ ui: { width, height } }], dir);
    assert.deepEqual([windowSize.width, windowSize.height], [width, height], `${dir}: the released handle stays`);
  }
});

test('a drag that the system cancels is not saved', async (context) => {
  const page = await openApp(context);
  Object.assign(windowSize, { width: 1200, height: 800 });
  page.find('[data-dir="br"]').fire('mousedown', { clientX: 0, clientY: 0 });
  firePage(window, 'mousemove', { clientX: 10, clientY: 10 });
  firePage(window, 'pointercancel');
  firePage(window, 'mousemove', { clientX: 50, clientY: 50 });
  firePage(window, 'mouseup');
  await settle();
  assert.deepEqual([windowSize.width, windowSize.height, sentTo('PUT /api/layout').length], [1210, 810, 0]);
});

test('a new message stays for its own time, not for the rest of the old one', (context) => {
  const waiting = new Map<number, () => void>();
  let lastId = 0;
  const { setTimeout: realSet, clearTimeout: realClear } = window;
  context.after(() => Object.assign(window, { setTimeout: realSet, clearTimeout: realClear }));
  Object.assign(window, {
    setTimeout: (run: () => void) => { waiting.set(++lastId, run); return lastId; },
    clearTimeout: (id: number) => waiting.delete(id),
  });
  showToast('first');
  showToast('second');
  assert.equal(waiting.size, 1, 'the time of the first message no longer runs');
  assert.deepEqual([ui.toast.visible, ui.toast.message], [true, 'second']);
  for (const run of waiting.values()) run();
  assert.equal(ui.toast.visible, false);
});

test('a screen reader is told an error at once and every other message in its turn', async (context) => {
  const page = await openApp(context);
  const [alert, status] = ['[role="alert"]', '[role="status"]'].map((role) => page.find('#ra-live-toast').find(role));
  const told = (): string[] => [alert, status].map((region) => region.textContent);
  assert.deepEqual(told(), ['', ''], 'both are there before the first message');
  showToast('It failed', 'error');
  await nextTick();
  assert.deepEqual(told(), ['It failed', '']);
  assert.ok(alert.find('.ra-toast').matches('.is-error.is-visible'));
  showToast('Saved', 'success', 1000, { href: '#compare', text: 'Open' });
  await nextTick();
  assert.deepEqual(told(), ['', 'Saved — Open']);
  assert.ok(status.find('.ra-toast').matches('.is-success.is-visible'));
  assert.ok(!alert.find('.ra-toast').matches('.is-visible'));
});
