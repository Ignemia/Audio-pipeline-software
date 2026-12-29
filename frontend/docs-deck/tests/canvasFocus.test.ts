// The drawing itself listens to the keyboard focus of its boxes.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { h } from 'vue';
import { mountComponent, settle } from './deckPage.ts';

const { default: RaPanZoomCanvas } = await import('../src/components/RaPanZoomCanvas.vue');

test('Tab to a box outside the view brings it into view', async () => {
  const App = {
    render: () => h(
      RaPanZoomCanvas,
      { content: { x: 0, y: 0, width: 900, height: 300 }, label: 'Modules' },
      { default: () => h('g', { id: 'far', tabindex: 0 }) }
    ),
  };
  const { page, unmount } = mountComponent(App);
  const [svg, box] = [page.find('svg'), page.find('#far')];
  svg.getBoundingClientRect = () => ({ left: 0, top: 0, width: 400, height: 300 });
  box.getBoundingClientRect = () => ({ left: 800, top: 20, width: 100, height: 40 });
  box.matches = (selector) => selector === ':focus-visible';
  box.fire('focusin');
  await settle();
  assert.equal(svg.find('g').attr('transform'), 'translate(-516 0) scale(1)');
  unmount();
});
