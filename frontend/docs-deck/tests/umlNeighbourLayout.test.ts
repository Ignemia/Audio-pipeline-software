// The class picture: users on the left, used classes on the right, and a count when some are left out.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { layoutUmlNeighbours } = await import('../src/components/umlNeighbourLayout.ts');

const cls = (id: number) => ({ id: `C${id}`, name: `C${id}`, module: '', file: '', line: 1, doc: '', bases: [], methods: [] });
const classes = Array.from({ length: 31 }, (_, id) => cls(id));
const uses = (srcId: number, dstId: number) => ({ srcId: `C${srcId}`, dstId: `C${dstId}`, kind: 'uses' as const });
const edges = [uses(0, 1), { srcId: 'C0', dstId: 'C1', kind: 'inherits' as const }];
for (let id = 2; id < 31; id += 1) edges.push(uses(id, 0));

test('used classes stand right of the chosen one, its users left, one arrow per direction', () => {
  const picture = layoutUmlNeighbours(classes[0]!, classes, edges, false);
  const xOf = (id: number) => picture.nodes.find((node) => node.cls.id === `C${id}`)!.x;
  assert.ok(xOf(2) < xOf(0) && xOf(0) < xOf(1));
  assert.deepEqual([picture.shown, picture.total], [14, 30]);
  assert.equal(picture.links.length, 14);
  assert.deepEqual(picture.links.filter((link) => link.kind === 'inherits').length, 1);
});

test('all related classes are drawn without covering each other when asked for', () => {
  const picture = layoutUmlNeighbours(classes[0]!, classes, edges, true);
  assert.deepEqual([picture.shown, picture.total], [30, 30]);
  const places = new Set(picture.nodes.map((node) => `${node.x}:${node.y}`));
  assert.equal(places.size, 31);
});
