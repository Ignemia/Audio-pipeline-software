import type { GraphEdge, NodeId, NodePositionMap } from '../types/pipeline';

export type DockSide = 'left' | 'right' | 'top' | 'bottom';

export function resolveEdgeDockSides(
  fromPos: { x: number; y: number },
  toPos: { x: number; y: number }
): { fromSide: DockSide; toSide: DockSide } {
  const dx = toPos.x - fromPos.x;
  const dy = toPos.y - fromPos.y;
  if (Math.abs(dy) > 90 && Math.abs(dy) > Math.abs(dx) * 0.38) {
    return dy >= 0 ? { fromSide: 'bottom', toSide: 'top' } : { fromSide: 'top', toSide: 'bottom' };
  }
  return dx >= 0 ? { fromSide: 'right', toSide: 'left' } : { fromSide: 'left', toSide: 'right' };
}

export function getPinAnchorCoords(
  nodeId: NodeId,
  side: DockSide,
  positions: NodePositionMap,
  toPin?: string
): { x: number; y: number } {
  const pos = positions[nodeId] ?? { x: 40, y: 40 };
  const w = 178;
  const h = nodeId === 'anc_filter' ? 112 : 96;
  const yOffset = toPin === 'pin-in-anc' ? h * 0.72 : h * 0.5;
  if (side === 'left') return { x: pos.x, y: pos.y + yOffset };
  if (side === 'right') return { x: pos.x + w, y: pos.y + h * 0.5 };
  if (side === 'top') return { x: pos.x + w * 0.5, y: pos.y };
  return { x: pos.x + w * 0.5, y: pos.y + h };
}

export function computeAdaptiveWireBezier(edge: GraphEdge, positions: NodePositionMap): string {
  const fromPos = positions[edge.fromNode] ?? { x: 0, y: 0 };
  const toPos = positions[edge.toNode] ?? { x: 200, y: 0 };
  const { fromSide, toSide } = resolveEdgeDockSides(fromPos, toPos);
  const p1 = getPinAnchorCoords(edge.fromNode, fromSide, positions);
  const p2 = getPinAnchorCoords(edge.toNode, toSide, positions, edge.toPin);
  const dist = Math.hypot(p2.x - p1.x, p2.y - p1.y);
  const tension = Math.max(15, Math.min(120, dist * 0.4));

  const offset = (pt: { x: number; y: number }, side: DockSide): { x: number; y: number } => {
    if (side === 'right') return { x: pt.x + tension, y: pt.y };
    if (side === 'left') return { x: pt.x - tension, y: pt.y };
    if (side === 'bottom') return { x: pt.x, y: pt.y + tension };
    return { x: pt.x, y: pt.y - tension };
  };
  const c1 = offset(p1, fromSide);
  const c2 = offset(p2, toSide);
  return `M ${p1.x} ${p1.y} C ${c1.x} ${c1.y}, ${c2.x} ${c2.y}, ${p2.x} ${p2.y}`;
}

export function kahnSortNodeIds(eligibleIds: NodeId[], edges: GraphEdge[]): NodeId[] {
  const idSet = new Set(eligibleIds);
  const inDegree = new Map<NodeId, number>();
  const adj = new Map<NodeId, NodeId[]>();
  for (const id of eligibleIds) {
    inDegree.set(id, 0);
    adj.set(id, []);
  }
  for (const e of edges) {
    if (idSet.has(e.fromNode) && idSet.has(e.toNode)) {
      adj.get(e.fromNode)!.push(e.toNode);
      inDegree.set(e.toNode, (inDegree.get(e.toNode) ?? 0) + 1);
    }
  }
  const queue = eligibleIds.filter((id) => (inDegree.get(id) ?? 0) === 0);
  const sorted: NodeId[] = [];
  while (queue.length > 0) {
    const cur = queue.shift()!;
    sorted.push(cur);
    for (const nxt of adj.get(cur) ?? []) {
      const rem = (inDegree.get(nxt) ?? 0) - 1;
      inDegree.set(nxt, rem);
      if (rem === 0) queue.push(nxt);
    }
  }
  return sorted;
}
