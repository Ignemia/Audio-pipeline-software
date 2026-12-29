import type { ClassEdgeKind, DecodedClass, DecodedEdge } from '../types/deck';

export const UML_VIEW_W = 800;
export const UML_BOX_W = 170;
export const UML_BOX_H = 44;
/** The tallest the picture is on the page; a longer one is moved through by dragging. */
export const UML_MAX_VIEW_H = 920;
const MIN_VIEW_H = 420;
/** The room that "Fit" leaves above and below the drawing. */
const FIT_ROOM = 80;
const MAX_NEIGHBOURS = 14;
const LEFT_X = 10;
const CENTER_X = (UML_VIEW_W - UML_BOX_W) / 2;
const RIGHT_X = UML_VIEW_W - UML_BOX_W - LEFT_X;
const ROW_STEP = 56;
const HEAD_H = 30;

export interface UmlBox {
  cls: DecodedClass;
  x: number;
  y: number;
  center: boolean;
}

export interface UmlLink {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  kind: ClassEdgeKind;
  /** The relation in words, shown when the pointer rests on the line. */
  title: string;
}

export interface UmlColumnHead {
  label: string;
  x: number;
}

export interface UmlPicture {
  nodes: UmlBox[];
  links: UmlLink[];
  heads: UmlColumnHead[];
  /** How many related classes are drawn, and how many there are. */
  shown: number;
  total: number;
  height: number;
  viewHeight: number;
}

/** One relation between two classes per direction; "inherits" stands for "uses" as well. */
function relationsOf(classId: string, edges: DecodedEdge[]): DecodedEdge[] {
  const byPair = new Map<string, DecodedEdge>();
  for (const edge of edges) {
    if (edge.srcId !== classId && edge.dstId !== classId) continue;
    const pair = `${edge.srcId}-${edge.dstId}`;
    if (byPair.get(pair)?.kind !== 'inherits') byPair.set(pair, edge);
  }
  return [...byPair.values()];
}

/** The arrow of a relation, from the side of one box to the facing side of the other. */
function linkBetween(source: UmlBox, target: UmlBox, kind: ClassEdgeKind): UmlLink {
  const rightwards = source.x < target.x;
  return {
    x1: source.x + (rightwards ? UML_BOX_W : 0),
    y1: source.y + UML_BOX_H / 2,
    x2: target.x + (rightwards ? 0 : UML_BOX_W),
    y2: target.y + UML_BOX_H / 2,
    kind,
    title: `${source.cls.name} ${kind === 'inherits' ? 'builds on' : 'uses'} ${target.cls.name}`,
  };
}

/**
 * The chosen class in the middle, the classes that use it on the left and the classes it uses on
 * the right. Only the first ones are drawn unless all are asked for.
 */
export function layoutUmlNeighbours(
  centerCls: DecodedClass,
  classes: DecodedClass[],
  edges: DecodedEdge[],
  showAll: boolean
): UmlPicture {
  const related = relationsOf(centerCls.id, edges);
  const byId = new Map(classes.map((cls) => [cls.id, cls]));
  const usedIds = new Set(related.filter((edge) => edge.srcId === centerCls.id).map((edge) => edge.dstId));
  const userIds = new Set(
    related.map((edge) => edge.srcId).filter((id) => id !== centerCls.id && !usedIds.has(id))
  );
  const uses = [...usedIds].map((id) => byId.get(id)).filter((cls): cls is DecodedClass => Boolean(cls));
  const users = [...userIds].map((id) => byId.get(id)).filter((cls): cls is DecodedClass => Boolean(cls));

  // half of the room for each side; what one side does not need goes to the other
  const half = MAX_NEIGHBOURS / 2;
  const rightCount = showAll ? uses.length : Math.min(uses.length, Math.max(half, MAX_NEIGHBOURS - users.length));
  const leftCount = showAll ? users.length : Math.min(users.length, MAX_NEIGHBOURS - rightCount);

  const rows = Math.max(1, leftCount, rightCount);
  const height = HEAD_H + rows * ROW_STEP;
  /** The boxes of one column, centred on the middle of the picture. */
  const column = (list: DecodedClass[], x: number): UmlBox[] =>
    list.map((cls, i) => ({ cls, x, y: HEAD_H + (i + (rows - list.length) / 2) * ROW_STEP, center: false }));

  const center: UmlBox = { cls: centerCls, x: CENTER_X, y: HEAD_H + ((rows - 1) / 2) * ROW_STEP, center: true };
  const left = column(users.slice(0, leftCount), LEFT_X);
  const right = column(uses.slice(0, rightCount), RIGHT_X);
  const nodes = [center, ...left, ...right];
  const boxById = new Map(nodes.map((node) => [node.cls.id, node]));
  const links: UmlLink[] = [];
  for (const edge of related) {
    const source = boxById.get(edge.srcId);
    const target = boxById.get(edge.dstId);
    if (source && target && source !== target) links.push(linkBetween(source, target, edge.kind));
  }
  const heads: UmlColumnHead[] = [];
  if (left.length > 0) heads.push({ label: 'used by', x: LEFT_X });
  if (right.length > 0) heads.push({ label: 'uses', x: RIGHT_X });
  const viewHeight = Math.min(UML_MAX_VIEW_H, Math.max(MIN_VIEW_H, height + FIT_ROOM));
  return { nodes, links, heads, shown: leftCount + rightCount, total: uses.length + users.length, height, viewHeight };
}
