// A cut way from the microphone to the output is said on the graph for as long as it lasts: nobody hears the user then.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nextTick } from 'vue';
import { resetPage, sentTo, settle } from './appHarness.ts';
import { mountComponent } from './mountComponent.ts';

Object.assign(window, { matchMedia: () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }) });
const { default: RaAppWorkstation } = await import('../src/RaAppWorkstation.vue');
const { connection } = await import('../src/workstation/connection.ts');
const { disconnectNode, removeEdge } = await import('../src/workstation/wsGraph.ts');
const { graphEdges } = await import('../src/workstation/wsState.ts');

const LINE = /^Your voice does not reach the output: a wire is missing\. Reset Wires$/;

test('a cut voice is said on the graph until the wires are reset', async () => {
  const { page, unmount } = mountComponent(RaAppWorkstation);
  await settle();
  resetPage();
  connection.online = true;
  const notice = page.find('#ra-page-graph').find('.ra-voice-cut');
  assert.equal(notice.attr('role'), 'status', 'a screen reader speaks it');
  assert.equal(notice.textContent, '');
  for (const cut of [() => removeEdge(graphEdges.value[0].id), () => disconnectNode('gate')]) {
    cut();
    await nextTick();
    assert.match(notice.textContent, LINE);
    const button = notice.find('button');
    button.fire('click');
    await nextTick();
    assert.equal(button.textContent, 'Really reset wires?');
    button.fire('click');
    await settle();
    assert.equal(notice.textContent, '');
  }
  assert.equal(sentTo('POST /api/graph/edges').length, 4);
  unmount();
});
