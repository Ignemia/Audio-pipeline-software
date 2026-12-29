// The flowchart reads from top to bottom, and no arrow runs through the box of another step.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { CfgMethodDoc } from '../src/types/deck.ts';
import './deckHarness.ts';

const { CFG_NODE_W, layoutCfg } = await import('../src/components/cfgLayout.ts');

/** The straight pieces of an arrow. */
function pieces(path: string): Array<[number, number, number, number]> {
  const points = [...path.matchAll(/[ML](-?[\d.]+),(-?[\d.]+)/g)].map((found) => [Number(found[1]), Number(found[2])]);
  return points.slice(1).map((point, i) => [points[i]![0]!, points[i]![1]!, point[0]!, point[1]!]);
}

/** The arrows of a flowchart with a piece that runs through the inside of a box. */
function crossings(cfg: CfgMethodDoc): string[] {
  const picture = layoutCfg(cfg);
  const boxes = [...picture.nodes.values()];
  return picture.arrows
    .filter((arrow) =>
      pieces(arrow.d).some(([x1, y1, x2, y2]) =>
        Array.from({ length: 41 }, (_, i) => i / 40).some((part) => {
          const x = x1 + (x2 - x1) * part;
          const y = y1 + (y2 - y1) * part;
          return boxes.some((box) => x > box.x && x < box.x + CFG_NODE_W && y > box.y && y < box.y + box.height);
        })
      )
    )
    .map((arrow) => arrow.d);
}

// for x in y: if x: return x; else skip a long step
const cfg: CfgMethodDoc = {
  fn: 'f',
  nodes: [
    [0, 'entry', 'enter f()'],
    [1, 'loop', 'for x in y'],
    [2, 'branch', 'if x'],
    [3, 'return', 'return x'],
    [4, 'stmt', `y.step(${'value, '.repeat(20)})`],
    [5, 'stmt', 'y.next()'],
    [6, 'exit', 'end'],
  ],
  edges: [
    [0, 1, 'next'],
    [1, 2, 'repeat'],
    [2, 3, 'yes'],
    [2, 4, 'no'],
    [4, 5, 'next'],
    [5, 1, 'back'],
    [1, 6, 'done'],
    [3, 6, 'then'],
  ],
};

test('a step stands below everything that leads to it', () => {
  const { nodes } = layoutCfg(cfg);
  for (const [source, target] of cfg.edges) {
    if (target > source) assert.ok(nodes.get(target)!.y > nodes.get(source)!.y + nodes.get(source)!.height);
  }
});

test('the main way goes straight down and the way out stands beside it', () => {
  const { nodes } = layoutCfg(cfg);
  assert.equal(nodes.get(4)!.x, nodes.get(2)!.x);
  assert.ok(nodes.get(3)!.x > nodes.get(4)!.x);
});

test('no arrow runs through a box, and the way back to a loop is at the left side', () => {
  assert.deepEqual(crossings(cfg), []);
  const picture = layoutCfg(cfg);
  const back = picture.arrows.find((arrow) => arrow.label === 'back')!;
  const leftmost = Math.min(...[...picture.nodes.values()].map((box) => box.x));
  assert.ok(Math.min(...pieces(back.d).map(([x]) => x)) < leftmost);
});
