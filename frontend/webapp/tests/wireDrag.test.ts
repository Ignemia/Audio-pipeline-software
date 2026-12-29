// The gestures on the canvas: a wire is dragged or clicked from pin to pin, and a card is moved.
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';
import { nextTick } from 'vue';
import { resetPage, sentTo, settle } from './appHarness.ts';
import { firePage, mountComponent, type PageNode } from './mountComponent.ts';

const { default: RaPipelineCanvas } = await import('../src/components/RaPipelineCanvas.vue');
const { WIRE_TITLE } = await import('../src/constants/canvasConstants.ts');
const { connection } = await import('../src/workstation/connection.ts');
const { activeNodes, graphEdges, nodePositions, popup, ui, windowSize } = await import('../src/workstation/wsState.ts');
const { cancelNodePopup } = await import('../src/workstation/wsPopup.ts');
const { contextMenu } = await import('../src/workstation/contextMenu.ts');

const { page } = mountComponent(RaPipelineCanvas);
Object.assign(page.find('#ra-nodes-container'), { clientWidth: 1146, clientHeight: 600 });
for (const card of page.findAll('.ra-node')) Object.assign(card, { offsetWidth: 240, offsetHeight: 150 });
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
  let clicked: PageNode | null = to;
  while (clicked && !clicked.contains(from)) clicked = clicked.parent;
  clicked?.fire('click');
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
  assert.equal(page.findAll('.ra-wires__temp').length, 1);
  pointer(pin('hpf', 'pin-in'));
  await nextTick();
  assert.deepEqual(wiresTo('hpf'), ['gate']);
  assert.equal(page.findAll('.ra-wires__temp').length, 0);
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

test('no press on a pin opens the settings of its node', () => {
  graphEdges.value = [];
  const card = page.find('[data-node-id="gate"]');
  const out = pin('gate', 'pin-out');
  pointer(out);
  pointer(out); // the second click ends the connection
  assert.equal(popup.nodeType, null, 'two clicks on the output');
  pointer(out);
  pointer(pin('hpf', 'pin-in'));
  assert.equal(popup.nodeType, null, 'the click that connects');
  pointer(pin('hpf', 'pin-in'));
  assert.deepEqual(wiresTo('hpf'), []);
  assert.equal(popup.nodeType, null, 'the click that disconnects');
  pointer(out, 50, card.find('.ra-node__title'));
  assert.equal(popup.nodeType, null, 'a wire let go over its own card');
});

test('a click on a card opens its settings', async () => {
  pointer(page.find('[data-node-id="gate"]').find('.ra-node__title'));
  assert.equal(popup.nodeType, 'gate');
  cancelNodePopup();
  await settle();
});

test('a dragged card stays where it is dropped and is saved', async () => {
  nodePositions.gate = { x: 100, y: 100 };
  pointer(page.find('[data-node-id="gate"]').find('.ra-node__title'), 50);
  await settle();
  assert.ok(nodePositions.gate.x > 100 && nodePositions.gate.y > 100);
  assert.equal(sentTo('PUT /api/layout').length, 1);
});

test('a card cannot be dragged off the canvas, in either window size', async () => {
  const title = page.find('[data-node-id="gate"]').find('.ra-node__title');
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

test('a click on a wire removes it, but not while it only ends a started connection', async () => {
  graphEdges.value = [{ id: 'w1', fromNode: 'gate', fromPin: 'pin-out', toNode: 'hpf', toPin: 'pin-in' }];
  await settle();
  const wire = page.find('.ra-wires__hitbox');
  // Browsers show a title element on a drawing, and ignore a title attribute there.
  assert.equal(page.find('.ra-wires__group').find('title').textContent, WIRE_TITLE);
  pointer(pin('input', 'pin-out'));
  pointer(wire);
  assert.deepEqual(wiresTo('hpf'), ['gate'], 'the press ended the connection');
  pointer(pin('output', 'pin-in'));
  assert.deepEqual(wiresTo('output'), [], 'no connection waits any more');
  pointer(wire);
  assert.deepEqual(wiresTo('hpf'), []);
});

test('a press and a right click between the cards do what they did', () => {
  const places = { ...nodePositions };
  pointer(page.find('#ra-canvas-bg'), 50);
  assert.deepEqual({ ...nodePositions }, places);
  assert.equal(popup.nodeType, null);
  page.find('#ra-canvas-bg').fire('contextmenu', { clientX: 5, clientY: 5 });
  assert.equal(contextMenu.target?.kind, 'canvas');
  contextMenu.target = null;
});
