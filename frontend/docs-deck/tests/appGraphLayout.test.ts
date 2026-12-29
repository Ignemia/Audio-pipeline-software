// The graph of the whole application: every class and relation is in it, and nothing covers anything.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import './deckHarness.ts';

const { buildAppGraph } = await import('../src/components/appGraphLayout.ts');
type Rect = { x: number; y: number; width: number; height: number };

const COLUMNS = ['Low', 'High', 'Empty'];
const SIZES: Record<string, number> = { 'src.a': 150, 'src.b': 1, 'src.c': 7 };
const classes = Object.entries(SIZES).flatMap(([module, count]) =>
  Array.from({ length: count }, (_, i) => {
    const name = `${module}.${i}`;
    return { id: name, name, module, file: '', line: 1, doc: '', bases: [], methods: [] };
  })
);
const modules = Object.keys(SIZES).map((module, i) => {
  const ids = classes.filter((cls) => cls.module === module).map((cls) => cls.id);
  return { module, layer: '', column: i === 2 ? 1 : 0, inputs: [], class_ids: ids, class_count: ids.length };
});
modules.push({ module: 'src', layer: '', column: 0, inputs: [], class_ids: [], class_count: 0 });
const edge = (srcId: string, dstId: string, kind: 'uses' | 'inherits' = 'uses') => ({ srcId, dstId, kind });
const edges = [
  edge('src.c.0', 'src.a.0'),
  edge('src.c.0', 'src.a.0', 'inherits'),
  edge('src.c.1', 'src.a.0'),
  edge('src.a.0', 'src.a.1'),
];

function build(...open: string[]) {
  return buildAppGraph(COLUMNS, modules, classes, edges, new Set(open));
}

function overlap(left: Rect, right: Rect): boolean {
  const beside = left.x + left.width <= right.x || right.x + right.width <= left.x;
  return !beside && left.y + left.height > right.y && right.y + right.height > left.y;
}

function anyOverlap(rects: Rect[]): boolean {
  return rects.some((rect, i) => rects.slice(i + 1).some((other) => overlap(rect, other)));
}

test('every class stands inside its module and covers no other', () => {
  const { boxes, bounds } = build(...Object.keys(SIZES));
  assert.deepEqual(boxes.map((box) => [box.mod.module, box.classes.length]), Object.entries(SIZES));
  assert.equal(anyOverlap(boxes), false);
  for (const box of boxes) {
    assert.equal(anyOverlap(box.classes), false);
    const right = Math.max(...box.classes.map((inner) => inner.x + inner.width));
    const bottom = Math.max(...box.classes.map((inner) => inner.y + inner.height));
    assert.ok(right <= box.x + box.width && bottom <= box.y + box.height);
    assert.ok(box.x + box.width <= bounds.x + bounds.width && box.y + box.height <= bounds.y + bounds.height);
  }
});

test('each relation is drawn once per direction, also between modules', () => {
  const { links } = build(...Object.keys(SIZES));
  assert.deepEqual(links.map((link) => `${link.from} ${link.kind} ${link.to}`), [
    'src.c.0 inherits src.a.0',
    'src.c.1 uses src.a.0',
    'src.a.0 uses src.a.1',
  ]);
});

test('a closed module stands for its classes and makes room', () => {
  const closed = build('src.b', 'src.c');
  assert.deepEqual(closed.links.map((link) => `${link.from} ${link.kind} ${link.to}`), [
    'src.c.0 inherits src.a',
    'src.c.1 uses src.a',
  ]);
  assert.equal(closed.boxes[0]!.classes.length, 0);
  assert.ok(closed.bounds.height < build(...Object.keys(SIZES)).bounds.height);
  assert.deepEqual(build().links.map((link) => `${link.from}>${link.to}`), ['src.c>src.a']);
});
