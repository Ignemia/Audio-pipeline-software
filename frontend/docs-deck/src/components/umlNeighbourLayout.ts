import { uniq } from 'lodash-es';
import type { DecodedClass, DecodedEdge } from '../types/deck';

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
  kind: string;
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
  const related = edges.filter((e) => e.srcId === centerCls.id || e.dstId === centerCls.id).slice(0, 14);
  const neighbors = uniq(related.map((e) => (e.srcId === centerCls.id ? e.dstId : e.srcId)))
    .map((id) => classes.find((c) => c.id === id))
    .filter((c): c is DecodedClass => Boolean(c));
  const nodes: UmlBox[] = [{ cls: centerCls, x: 310, y: 185, center: true }];
  neighbors.forEach((neighbor, index) => {
    const angle = (index / Math.max(1, neighbors.length)) * Math.PI * 2;
    nodes.push({ cls: neighbor, x: 310 + Math.cos(angle) * 240, y: 185 + Math.sin(angle) * 145, center: false });
  });
  const byId = new Map(nodes.map((node) => [node.cls.id, node]));
  const links = related
    .map((e) => {
      const source = byId.get(e.srcId);
      const target = byId.get(e.dstId);
      if (!source || !target) return null;
      return { x1: source.x + 85, y1: source.y + 22, x2: target.x + 85, y2: target.y + 22, kind: e.kind };
    })
    .filter((link): link is UmlLink => Boolean(link));
  return { nodes, links };
}
