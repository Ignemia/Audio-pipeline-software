// The gestures on the canvas: a wire is dragged or clicked from pin to pin, and a card is moved.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { resetPage, sentTo, settle } from './appHarness.ts';
import { firePage, mountComponent, type PageNode } from './mountComponent.ts';

const { default: PipelineCanvas } = await import('../src/components/PipelineCanvas.vue');
const { connection } = await import('../src/workstation/connection.ts');
const { activeNodes, graphEdges, nodePositions, popup, ui, windowSize } = await import('../src/workstation/wsState.ts');

const { page } = mountComponent(PipelineCanvas);
Object.assign(page.find('#nodes-container'), { clientWidth: 1146, clientHeight: 600 });
for (const card of page.findAll('.ra-audio-node')) Object.assign(card, { offsetWidth: 240, offsetHeight: 150 });
let underPointer: PageNode | null = null;
Object.assign(document, { elementFromPoint: () => underPointer });

const pin = (node: string, name: string): PageNode => page.find(`[data-node-id="${node}"]`).find(`[data-pin="${name}"]`);
const wiresTo = (node: string): string[] => graphEdges.value.filter(({ toNode }) => toNode === node).map(({ fromNode }) => fromNode);

/** Press on an element, move by so many pixels and let go over another one; the browser sends a click for it. */
function pointer(from: PageNode, by = 0, to: PageNode = from): void {
  from.fire('pointerdown', { clientX: 0, clientY: 0 });
  firePage(document, 'pointerdown', { target: from });
  underPointer = to;
  if (by) firePage(window, 'pointermove', { clientX: by, clientY: by });
  firePage(window, 'pointerup', { clientX: by, clientY: by });
}

beforeEach(async () => {
  await settle();
  resetPage();
  connection.online = true;
  for (const id of ['input', 'gate', 'hpf', 'output'] as const) activeNodes.add(id);
  graphEdges.value = [];
  popup.nodeType = null;
  ui.justDraggedNode = false;
  await nextTick();
});

test('a wire dragged from an output to an input connects the two', () => {
  pointer(pin('gate', 'pin-out'), 50, pin('hpf', 'pin-in'));
  assert.deepEqual(wiresTo('hpf'), ['gate']);
});

test('two clicks connect as well, and a dashed wire waits between them', async () => {
  pointer(pin('gate', 'pin-out'));
  firePage(window, 'pointermove', { clientX: 5, clientY: 5 });
  await nextTick();
  assert.equal(page.findAll('.ra-wire-temp').length, 1);
  pointer(pin('hpf', 'pin-in'));
  await nextTick();
  assert.deepEqual(wiresTo('hpf'), ['gate']);
  assert.equal(page.findAll('.ra-wire-temp').length, 0);
});

test('a wire that is dragged ends a connection that was started by a click', () => {
  pointer(pin('gate', 'pin-out'));
  pointer(pin('input', 'pin-out'), 50, page);
  pointer(pin('hpf', 'pin-in'));
  assert.deepEqual(wiresTo('hpf'), []);
});

test('Escape and a press beside the pins end a connection that was started by a click', () => {
  for (const cancel of [() => firePage(document, 'keydown', { key: 'Escape' }), () => firePage(document, 'pointerdown', { target: page })]) {
    pointer(pin('gate', 'pin-out'));
    cancel();
    pointer(pin('hpf', 'pin-in'));
    assert.deepEqual(wiresTo('hpf'), []);
  }
});

test('a dragged card stays where it is dropped and is saved', async () => {
  nodePositions.gate = { x: 100, y: 100 };
  pointer(page.find('[data-node-id="gate"]').find('.ra-node-title'), 50);
  await settle();
  assert.ok(nodePositions.gate.x > 100 && nodePositions.gate.y > 100);
  assert.equal(sentTo('PUT /api/layout').length, 1);
});

test('a card cannot be dragged off the canvas, in either window size', async () => {
  const title = page.find('[data-node-id="gate"]').find('.ra-node-title');
  for (const [size, last] of [[{ width: 1200, height: 800 }, { x: 906, y: 450 }], [{ width: 720, height: 480 }, { x: 1510, y: 450 / 0.56 }]] as const) {
    Object.assign(windowSize, size);
    nodePositions.gate = { x: 100, y: 100 };
    pointer(title, 5000);
    assert.deepEqual({ x: Math.round(nodePositions.gate.x), y: Math.round(nodePositions.gate.y) }, { x: last.x, y: Math.round(last.y) });
    pointer(title, -9000);
    assert.deepEqual({ ...nodePositions.gate }, { x: 10, y: 10 });
  }
  Object.assign(windowSize, { width: 1200, height: 800 });
  await settle();
});
