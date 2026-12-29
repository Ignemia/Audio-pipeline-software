// What a mouse can open on the graph and in the dialogs, the keyboard opens as well.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { settle } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { default: RaHelpBtn } = await import('../src/components/panels/RaHelpBtn.vue');
const { default: RaPipelineCanvas } = await import('../src/components/RaPipelineCanvas.vue');
const { cancelNodePopup } = await import('../src/workstation/wsPopup.ts');
const { closeContextMenu, contextMenu } = await import('../src/workstation/contextMenu.ts');
const { popup, ui } = await import('../src/workstation/wsState.ts');

const { default: RaAddNodeDropup } = await import('../src/components/RaAddNodeDropup.vue');
const { default: RaAppStatusBar } = await import('../src/components/RaAppStatusBar.vue');
const { default: RaReviewTrackCard } = await import('../src/components/RaReviewTrackCard.vue');
const { comparePlayer } = await import('../src/review/comparePlayer.ts');
const { review } = await import('../src/review/reviewState.ts');
const { engineHealth } = await import('../src/workstation/statePoll.ts');
const { nextTick } = await import('vue');

const { page: canvas } = mountComponent(RaPipelineCanvas);
const card = canvas.find('[data-node-id="gate"]');

beforeEach(async () => {
  cancelNodePopup();
  await settle();
});

test('Enter and Space open the settings of the card that has the focus', () => {
  assert.equal(card.tabIndex, 0);
  for (const [key, code] of [['Enter', 'Enter'], [' ', 'Space']]) {
    card.fire('keydown', { key, code, shiftKey: false });
    assert.equal(popup.nodeType, 'gate', code);
    cancelNodePopup();
  }
});

test('a card says that its menu opens with a key, and the menu offers connecting', () => {
  assert.match(card.attr('aria-description') ?? '', /menu key or Shift\+F10.*connect/);
  card.fire('contextmenu', { clientX: 0, clientY: 0 });
  assert.ok(contextMenu.items.some((item) => item.action === 'connect'));
  closeContextMenu();
});

test('a key pressed on a button of the card belongs to the button', () => {
  card.find('.ra-monitor-btn').fire('keydown', { key: 'Enter', shiftKey: false });
  assert.equal(popup.nodeType, null);
});

test('the help mark is a button that says what it explains', () => {
  const { page } = mountComponent(RaHelpBtn, { helpKey: 'comp_ratio' });
  const [mark] = page.children;
  assert.deepEqual([mark.tag, mark.attr('type')], ['button', 'button']);
  assert.match(mark.attr('aria-label') ?? '', /^Help: \w+/);
  mark.fire('click');
  assert.equal(ui.help?.key, 'comp_ratio');
  ui.help = null;
});

test('the reason behind a fault can be reached and is spoken', () => {
  engineHealth.dspHealth = { degraded: false, consecutive: 0, bypassed: [], failing: [], faulted: [], errorCount: 2, lastError: 'boom' };
  const pill = mountComponent(RaAppStatusBar).page.find('#ra-dsp-health-pill');
  assert.equal(pill.tabIndex, 0);
  assert.match(pill.attr('aria-description') ?? '', /boom/);
  engineHealth.dspHealth = null;
});

test('the arrow keys, Home and End move in a take', () => {
  const { page, unmount } = mountComponent(RaReviewTrackCard, { track: 'raw', name: 'Raw', isHeard: true });
  const wave = page.find('[role="slider"]');
  assert.equal(wave.tabIndex, 0);
  const places: number[] = [];
  const original = { seekTo: comparePlayer.seekTo, getDurationSec: comparePlayer.getDurationSec };
  Object.assign(comparePlayer, { seekTo: (place: number) => places.push(place), getDurationSec: () => 20 });
  review.positionSec = 5;
  for (const key of ['ArrowLeft', 'ArrowRight', 'Home', 'End']) assert.equal(wave.fire('keydown', { key }), false, key);
  assert.equal(wave.fire('keydown', { key: ' ' }), true, 'Space stays the key of Play');
  assert.deepEqual(places, [4, 6, 0, 20]);
  Object.assign(comparePlayer, original);
  review.positionSec = 0;
  unmount();
});

test('the add node menu names its buttons and says whether it is open', async () => {
  const { page } = mountComponent(RaAddNodeDropup);
  const names = page.findAll('.ra-add-node__action').map((button) => button.attr('aria-label'));
  assert.equal(new Set(names).size, names.length);
  assert.ok(names.every((name) => name && name.length > 'Add '.length));
  const opener = page.find('#ra-btn-add-node');
  assert.equal(opener.attr('aria-expanded'), 'false');
  opener.fire('click');
  await nextTick();
  assert.equal(opener.attr('aria-expanded'), 'true');
  ui.dropupOpen = false;
});
