// The right-click menu offers only what makes sense for its target.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { menuItemsFor, type NodeMenuFacts } from '../src/constants/contextMenu.ts';

const NODE: NodeMenuFacts = { isBypassed: false, isMonitored: true, isConnected: true, canConnect: true, isRemovable: true, isLocked: false };
const actionsOf = (facts: NodeMenuFacts | null): string[] => menuItemsFor(facts).map((item) => item.action);
const labelsOf = (facts: NodeMenuFacts): string[] => menuItemsFor(facts).map((item) => item.label);

test('a filter offers every node action', () => {
  assert.deepEqual(actionsOf(NODE), ['open', 'power', 'monitor', 'connect', 'disconnect', 'remove']);
});

test('the microphone and the output cannot be removed', () => {
  assert.ok(!actionsOf({ ...NODE, isRemovable: false }).includes('remove'));
});

test('a node without wires has nothing to disconnect', () => {
  assert.ok(!actionsOf({ ...NODE, isConnected: false }).includes('disconnect'));
});

test('a locked node has no menu', () => {
  assert.deepEqual(actionsOf({ ...NODE, isLocked: true }), []);
});

test('the labels say what a click does', () => {
  assert.ok(labelsOf(NODE).includes('Turn off') && labelsOf(NODE).includes('Remove from monitor'));
  const other = labelsOf({ ...NODE, isBypassed: true, isMonitored: false });
  assert.ok(other.includes('Turn on') && other.includes('Add to monitor'));
});

test('the empty canvas offers the graph actions', () => {
  assert.deepEqual(actionsOf(null), ['add', 'arrange', 'resetWiring']);
  assert.deepEqual(menuItemsFor(null).map((item) => item.label), ['Add filter', 'Auto-Arrange', 'Reset Wires']);
});
