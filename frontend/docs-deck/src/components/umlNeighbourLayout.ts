import { uniq } from 'lodash-es';
import type { ClassEdgeKind, DecodedClass, DecodedEdge } from '../types/deck';

export const UML_VIEW_W = 800;
export const UML_VIEW_H = 420;
export const UML_BOX_W = 170;
export const UML_BOX_H = 44;
const CENTER_X = 310;
const CENTER_Y = 185;
const RING_X = 240;
const RING_Y = 145;
const MAX_RELATIONS = 14;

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
}

export interface UmlPicture {
  nodes: UmlBox[];
  links: UmlLink[];
}

/** The chosen class in the middle and the classes it is related to in a ring around it. */
export function layoutUmlNeighbours(
  centerCls: DecodedClass | null,
  classes: DecodedClass[],
  edges: DecodedEdge[]
): UmlPicture {
  if (!centerCls) return { nodes: [], links: [] };
  const related = edges.filter((e) => e.srcId === centerCls.id || e.dstId === centerCls.id).slice(0, MAX_RELATIONS);
  const neighbors = uniq(related.map((e) => (e.srcId === centerCls.id ? e.dstId : e.srcId)))
    .map((id) => classes.find((c) => c.id === id))
    .filter((c): c is DecodedClass => Boolean(c));
  const nodes: UmlBox[] = [{ cls: centerCls, x: CENTER_X, y: CENTER_Y, center: true }];
  neighbors.forEach((neighbor, index) => {
    const angle = (index / Math.max(1, neighbors.length)) * Math.PI * 2;
    const x = CENTER_X + Math.cos(angle) * RING_X;
    const y = CENTER_Y + Math.sin(angle) * RING_Y;
    nodes.push({ cls: neighbor, x, y, center: false });
  });
  const byId = new Map(nodes.map((node) => [node.cls.id, node]));
  const links = related
    .map((e) => {
      const source = byId.get(e.srcId);
      const target = byId.get(e.dstId);
      if (!source || !target) return null;
      const halfW = UML_BOX_W / 2;
      const halfH = UML_BOX_H / 2;
      const start = { x1: source.x + halfW, y1: source.y + halfH };
      return { ...start, x2: target.x + halfW, y2: target.y + halfH, kind: e.kind };
    })
    .filter((link): link is UmlLink => Boolean(link));
  return { nodes, links };
}
