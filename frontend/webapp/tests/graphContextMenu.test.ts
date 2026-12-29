// The right-click menu goes away as soon as what it was opened on moves or leaves the page.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import './appHarness.ts';
import { body, firePage, mountComponent } from './mountComponent.ts';

const { default: RaGraphContextMenu } = await import('../src/components/RaGraphContextMenu.vue');
const { contextMenu, openContextMenu } = await import('../src/workstation/contextMenu.ts');
const { activeTab } = await import('../src/workstation/useAppTab.ts');

mountComponent(RaGraphContextMenu);
beforeEach(async () => {
  activeTab.value = 'graph';
  openContextMenu({ kind: 'canvas' }, 10, 10);
  await nextTick();
  assert.equal(body.findAll('#ra-graph-context-menu').length, 1);
});

test('scrolling closes the menu', async () => {
  firePage(document, 'scroll');
  await nextTick();
  assert.equal(body.findAll('#ra-graph-context-menu').length, 0);
});

test('another view closes the menu', async () => {
  activeTab.value = 'stats';
  await nextTick();
  assert.equal(contextMenu.target, null);
});

test('a chosen entry closes the menu', () => {
  body.find('[data-action="arrange"]').fire('click');
  assert.equal(contextMenu.target, null);
});
