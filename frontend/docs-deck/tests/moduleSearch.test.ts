// The module map: its search moves the view only for a whole name, and its arrows point to what is used.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { h, ref } from 'vue';
import { mountComponent, settle } from './deckPage.ts';

const { buildModuleCanvasLayout, isModuleName } = await import('../src/components/moduleCanvasLayout.ts');
const { default: RaPageModuleFlow } = await import('../src/pages/RaPageModuleFlow.vue');

const modules = ['src.eq', 'src.equalizer'].map((module) => {
  return { module, layer: '', column: 0, inputs: [], class_ids: [], class_count: 1 };
});

test('a part of a name is no choice from the list', () => {
  assert.equal(isModuleName(modules, 'src.eq'), true);
  assert.equal(isModuleName(modules, 'eq'), false);
  assert.equal(isModuleName(modules, ''), false);
});

test('the map moves for Enter or a whole name, not for typing a part or leaving the field', async () => {
  const shown = modules.map((mod) => ({ ...mod, class_ids: ['a'] }));
  const chosen = ref<string>();
  // like the deck itself: the page asks for an address, and the address names the module
  const App = {
    render: () => h(RaPageModuleFlow, {
      columns: ['low'], modules: shown, classes: [], edges: [], selectedMod: chosen.value,
      onNavigate: (target: { mod?: string }) => void (chosen.value = target.mod),
    }),
  };
  const { page, unmount } = mountComponent(App);
  const field = page.find('.ra-modcanvas__search');
  /** Where the map is, and the module of the address. */
  const place = (): Array<string | null | undefined> => [page.find('svg').find('g').attr('transform'), chosen.value];
  /** Put a text into the field, as typing does. */
  const type = (value: string): boolean => Object.assign(field, { value }).fire('input');
  await settle();
  const start = place();

  type('eq');
  for (const event of ['change', 'blur', 'focusout']) field.fire(event);
  await settle();
  assert.deepEqual(place(), start);

  field.fire('keydown', { key: 'Enter' });
  await settle();
  const found = place();
  assert.equal(found[1], 'src.eq');
  assert.notEqual(found[0], start[0]);

  type('src.equalizer');
  await settle();
  assert.equal(chosen.value, 'src.equalizer');
  assert.notEqual(place()[0], found[0]);
  unmount();
});

test('an arrow of the module map goes from the module that imports to the one it uses', () => {
  const pair = [
    { ...modules[0], class_ids: ['a'] },
    { ...modules[1], column: 1, inputs: ['src.eq'], class_ids: ['b'] },
  ];
  const { links, boxes } = buildModuleCanvasLayout(['low', 'high'], pair, [], [], new Set());
  assert.deepEqual(links.map((link) => [link.from, link.to]), [['src.equalizer', 'src.eq']]);
  // the path ends, where the arrow head is, at the right edge of the used module
  const used = boxes.find((box) => box.mod.module === 'src.eq');
  assert.ok(used && links[0].d.endsWith(`${used.x + used.width} ${used.y + used.height / 2}`), links[0].d);
});
