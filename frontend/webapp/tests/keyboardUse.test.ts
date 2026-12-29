// What a mouse can open on the graph and in the dialogs, the keyboard opens as well.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { settle } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

const { default: HelpBtn } = await import('../src/components/panels/HelpBtn.vue');
const { default: PipelineCanvas } = await import('../src/components/PipelineCanvas.vue');
const { cancelNodePopup } = await import('../src/workstation/wsPopup.ts');
const { popup, ui } = await import('../src/workstation/wsState.ts');

const { page: canvas } = mountComponent(PipelineCanvas);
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

test('a key pressed on a button of the card belongs to the button', () => {
  card.find('.ra-node-monitor-btn').fire('keydown', { key: 'Enter', shiftKey: false });
  assert.equal(popup.nodeType, null);
});

test('the help mark is a button that says what it explains', () => {
  const { page } = mountComponent(HelpBtn, { helpKey: 'comp_ratio' });
  const [mark] = page.children;
  assert.deepEqual([mark.tag, mark.attr('type')], ['button', 'button']);
  assert.match(mark.attr('aria-label') ?? '', /^Help: \w+/);
  mark.fire('click');
  assert.equal(ui.help?.key, 'comp_ratio');
  ui.help = null;
});
