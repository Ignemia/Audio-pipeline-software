// A screen reader can go into a sequence diagram and read who takes part and the numbered messages.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mountComponent } from './deckPage.ts';

const { default: RaPlanSequenceSvg } = await import('../src/components/RaPlanSequenceSvg.vue');

test('the drawing is a named group of texts, not one picture', () => {
  const sequence = {
    id: 's1', title: 'Start', participants: ['App', 'Engine'],
    messages: [{ from: 'App', to: 'Engine', text: 'm_start()' }, { from: 'Engine', to: 'App', text: 'true' }],
  };
  const { page, unmount } = mountComponent(RaPlanSequenceSvg, { sequence });
  const drawing = page.find('svg');
  assert.equal(drawing.attr('role'), 'group'); // role "img" hides everything inside
  assert.equal(drawing.attr('aria-label'), 'Sequence: Start');
  assert.equal(drawing.textContent, 'App Engine 1. m_start() 2. true');
  unmount();
});
