// A relation of a plan never runs through the box of a class it does not join.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { layoutPlanDiagram } = await import('../src/components/planDiagramLayout.ts');

const planned = (name: string, layer: string) => ({
  name,
  layer,
  stereotype: 'class' as const,
  change: 'new' as const,
  module: '',
  doc: '',
  attributes: [],
  methods: [],
});

/** The straight pieces of a path made of one M followed by H and V commands. */
function segments(path: string): Array<[number, number, number, number]> {
  const pieces: Array<[number, number, number, number]> = [];
  let x = 0;
  let y = 0;
  for (const [, command, first, second] of path.matchAll(/([MHV])(-?[\d.]+)(?:,(-?[\d.]+))?/g)) {
    const nextX = command === 'V' ? x : Number(first);
    const nextY = command === 'V' ? Number(first) : command === 'M' ? Number(second) : y;
    if (command !== 'M') pieces.push([x, y, nextX, nextY]);
    x = nextX;
    y = nextY;
  }
  return pieces;
}

test('a relation across a further column passes between its boxes, both ways', () => {
  const classes = [planned('Left', 'a'), planned('Between', 'b'), planned('Right', 'c')];
  const relations = [
    { src: 'Left', dst: 'Right', kind: 'uses' as const, label: '' },
    { src: 'Right', dst: 'Left', kind: 'uses' as const, label: '' },
  ];
  const diagram = layoutPlanDiagram(classes, relations, ['a', 'b', 'c']);
  const between = diagram.boxes.find((box) => box.cls.name === 'Between')!;
  assert.equal(diagram.edges.length, 2);
  for (const edge of diagram.edges) {
    for (const [x1, y1, x2, y2] of segments(edge.d)) {
      const inX = Math.max(x1, x2) > between.x && Math.min(x1, x2) < between.x + between.width;
      const inY = Math.max(y1, y2) > between.y && Math.min(y1, y2) < between.y + between.height;
      assert.ok(!(inX && inY), edge.d);
    }
  }
});
