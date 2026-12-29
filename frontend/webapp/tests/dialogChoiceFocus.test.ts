// A choice in a node dialog leaves its button on the page: the keyboard focus stays, and the button says it is chosen.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { answers, resetPage, settle } from './appHarness.ts';
import { mountComponent, PageNode } from './mountComponent.ts';

Object.assign(window, { requestAnimationFrame: () => 0, cancelAnimationFrame: () => {} });
Object.assign(PageNode.prototype, { getContext: () => null }); // nothing is drawn here

const { default: RaNodeModal } = await import('../src/components/RaNodeModal.vue');
const { connection } = await import('../src/workstation/connection.ts');
const { cancelNodePopup, openNodePopup } = await import('../src/workstation/wsPopup.ts');
const { popup } = await import('../src/workstation/wsState.ts');

const { page } = mountComponent(RaNodeModal);

/** The place of the chosen one of these buttons. */
const chosenOf = (buttons: PageNode[]): number => buttons.findIndex((button) => button.attr('aria-pressed') === 'true');

beforeEach(async () => {
  cancelNodePopup();
  await settle();
  resetPage();
  connection.online = true;
});

test('a pressed choice keeps the focus and is marked as chosen', async () => {
  openNodePopup('hpf');
  await settle();
  const buttons = page.findAll('.ra-segments__btn');
  const next = buttons[(chosenOf(buttons) + 1) % buttons.length];
  next.focus();
  next.fire('click');
  await settle();
  assert.equal(page.contains(next), true, 'the button is still on the page');
  assert.equal(document.activeElement as unknown, next);
  assert.equal(next.attr('aria-pressed'), 'true');
});

test('a refused choice goes back without taking the button away', async () => {
  answers['PUT /api/nodes/hpf'] = { isRefused: true };
  openNodePopup('hpf');
  await settle();
  const buttons = page.findAll('.ra-segments__btn');
  const before = chosenOf(buttons);
  const next = buttons[(before + 1) % buttons.length];
  next.fire('click');
  await settle();
  assert.equal(page.contains(next), true);
  assert.equal(chosenOf(buttons), before);
});

test('a chosen preset keeps its list and fills the sliders', async () => {
  openNodePopup('comp');
  await settle();
  const list = page.find('.ra-preset-bar__select');
  const slider = page.find('.ra-param-card__slider');
  const values = new Set<unknown>();
  for (const option of list.findAll('option').slice(1)) {
    list.fire('change', { target: { value: option.attr('value') } });
    await settle();
    assert.equal(page.contains(list) && page.contains(slider), true);
    assert.equal(list.attr('value'), option.attr('value'));
    values.add(slider.attrs.value);
  }
  assert.ok(values.size > 1, 'the slider follows the preset');
});

test('another number of bands keeps its button, and a typing slip shows the number in use', async () => {
  openNodePopup('eq');
  await settle();
  const chips = page.findAll('.ra-eq__chip');
  const other = chips.find((chip) => chip.attr('aria-pressed') === 'false')!;
  other.fire('click');
  await settle();
  assert.equal(page.contains(other), true);
  assert.equal(other.attr('aria-pressed'), 'true');
  assert.equal(page.findAll('.ra-fader').length, popup.tempState?.bandCount);
  const field = { value: 'many' };
  page.find('#ra-eq-band-count').fire('change', { target: field });
  assert.equal(field.value, String(popup.tempState?.bandCount));
});
