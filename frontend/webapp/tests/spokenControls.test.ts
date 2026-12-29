// With a screen reader every setting of the dialogs has a name, and every choice says whether it is chosen.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextTick } from 'vue';
import './appHarness.ts';
import { mountComponent } from './mountComponent.ts';
import { openPanel, openPanels, panelPart } from './nodePanels.ts';

test('every slider, list and typed value has a name, and a slider says its value in words', async () => {
  const pages = (await openPanels()).map(({ page }) => page);
  // A tick box stands inside its label.
  const inputs = pages.flatMap((page) => page.querySelectorAll('input, select')
    .filter((input) => input.attr('type') !== 'checkbox').map((input) => ({ page, input })));
  assert.ok(inputs.length > 70);
  const unnamed = inputs.filter(({ page, input }) => !input.attr('aria-label') && !page.findAll(`[for="${input.attr('id')}"]`).length);
  assert.deepEqual(unnamed.map(({ input }) => input.attrs), []);
  const silent = inputs.filter(({ input }) => input.matches('.ra-param-card__slider') && !input.attr('aria-valuetext'));
  assert.deepEqual(silent.map(({ input }) => input.attr('aria-label')), []);
});

test('every choice button reports whether it is chosen, and its group says of what', async () => {
  const groups = (await openPanels()).flatMap(({ page }) => page.findAll('[role="group"]'));
  assert.ok(groups.length > 25);
  for (const group of groups) {
    const buttons = group.findAll('.ra-segments__btn');
    assert.ok(group.attr('aria-label'), buttons.map((button) => button.textContent).join());
    assert.deepEqual(buttons.filter((button) => button.attr('aria-pressed') === null).map((button) => button.textContent), []);
    assert.ok(buttons.filter((button) => button.attr('aria-pressed') === 'true').length <= 1, group.attr('aria-label') ?? '');
  }
});

test('a press on a choice is taken and shown', async () => {
  const chosen: unknown[] = [];
  const { page } = mountComponent(await panelPart('RaParamChoice'), {
    label: 'Mode', help: 'comp_detect_mode', value: false, onChange: (value: unknown) => chosen.push(value),
    options: [{ value: true, label: 'On' }, { value: false, label: 'Off' }],
  });
  const [on, off] = page.findAll('.ra-segments__btn');
  assert.deepEqual([on.attr('aria-pressed'), off.attr('aria-pressed')], ['false', 'true']);
  on.fire('click');
  assert.deepEqual(chosen, [true]);
});

test('a lock button keeps its name and says whether it is on', async () => {
  const { page } = await openPanel('eq', true);
  for (const [id, name, isOn] of [['freq', 'Lock frequency', true], ['gain', 'Lock gain', false]] as const) {
    const button = page.find(`#ra-btn-eq-lock-${id}`);
    assert.deepEqual([button.textContent, button.attr('aria-pressed')], [name, String(isOn)]);
    button.fire('click');
    await nextTick();
    assert.deepEqual([button.textContent, button.attr('aria-pressed')], [name, String(!isOn)]);
  }
});

test('the buttons of the title bar are named after the size they set', async () => {
  const { default: RaAppTitleBar } = await import('../src/components/RaAppTitleBar.vue');
  const buttons = mountComponent(RaAppTitleBar, { isTestEnv: false }).page.findAll('button');
  const names = ['Small window', 'Large window', 'Normal size'];
  assert.deepEqual(buttons.map((button) => button.attr('aria-label')), names);
  assert.deepEqual(buttons.map((button) => button.attr('title')), names);
});

test('every curve is a picture with a name', async () => {
  const curves = (await openPanels()).flatMap(({ page }) => page.findAll('canvas'))
    .filter((curve) => curve.attr('aria-hidden') !== 'true'); // the live spectrum behind a curve
  assert.ok(curves.length > 1);
  assert.deepEqual(curves.filter((curve) => curve.attr('role') !== 'img' || !curve.attr('aria-label')).map((curve) => curve.attrs), []);
});

test('"Lock gain" also locks the faders and number boxes of the bands', async () => {
  for (const lockVertical of [false, true]) {
    const { page } = await openPanel('eq', false, { lockVertical });
    const bands = [...page.findAll('.ra-fader__slider'), ...page.findAll('.ra-fader__gain')];
    assert.ok(bands.length > 1);
    assert.deepEqual(bands.map((input) => input.disabled), bands.map(() => lockVertical));
    assert.equal(page.find('.ra-eq__output').disabled, false);
  }
});
