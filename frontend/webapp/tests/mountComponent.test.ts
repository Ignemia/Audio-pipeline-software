// The page of plain objects behaves like a browser where the component tests rely on it.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './appHarness.ts';
import { fireResize, mountComponent, PageNode } from './mountComponent.ts';

const { h, vShow, withDirectives } = await import('vue');

test('a listener that was removed hears nothing', () => {
  const node = new PageNode('div');
  const heard: string[] = [];
  const stays = (): void => void heard.push('stays');
  const leaves = (): void => void heard.push('leaves');
  node.addEventListener('click', stays);
  node.addEventListener('click', leaves);
  node.removeEventListener('click', leaves);
  node.fire('click');
  assert.deepEqual(heard, ['stays']);
});

test('v-show hides an element and everything in it', () => {
  const Panel = { render: () => withDirectives(h('div', [h('button')]), [[vShow, false]]) };
  const button = mountComponent(Panel).page.find('button');
  assert.equal(button.getClientRects().length, 0);
  assert.equal(button.offsetParent, null);
});

test('a test reports a new size to whoever still watches', () => {
  const node = new PageNode('canvas');
  let told = 0;
  const observer = new ResizeObserver(() => void (told += 1));
  observer.observe(node as unknown as Element);
  assert.equal(fireResize(node), 1);
  observer.disconnect();
  assert.equal(fireResize(node), 0);
  assert.equal(told, 1);
});
