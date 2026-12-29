// One change of the wiring, made again on another wiring.
import type { GraphEdge } from '../types/pipeline';
import type { Wiring } from './pageValues';

/** True when both wires run from the same pin to the same pin; the ids do not count. */
function isSameWire(one: GraphEdge, other: GraphEdge): boolean {
  return one.fromNode === other.fromNode && one.fromPin === other.fromPin && isSameInput(one, other);
}

/** True when both wires end in the same input. */
function isSameInput(one: GraphEdge, other: GraphEdge): boolean {
  return one.toNode === other.toNode && one.toPin === other.toPin;
}

/** The wires of the first list that the second one does not have. */
function wiresMissingIn(edges: GraphEdge[], others: GraphEdge[]): GraphEdge[] {
  return edges.filter((wire) => !others.some((other) => isSameWire(wire, other)));
}

/** True when both lists hold the same wires, in any order. */
export function hasSameWires(edges: GraphEdge[], others: GraphEdge[]): boolean {
  return edges.length === others.length && wiresMissingIn(edges, others).length === 0;
}

/**
 * Make the change from `before` to `after` on another wiring. Null when it makes no sense there: a wire or
 * card it takes away is not there, a card it adds is there already, or a new wire has no card or free input.
 */
export function repeatWiringChange(before: Wiring, after: Wiring, current: Wiring): Wiring | null {
  const removedWires = wiresMissingIn(before.edges, after.edges);
  const addedWires = wiresMissingIn(after.edges, before.edges);
  const removedNodes = before.activeNodes.filter((id) => !after.activeNodes.includes(id));
  const addedNodes = after.activeNodes.filter((id) => !before.activeNodes.includes(id));
  if (wiresMissingIn(removedWires, current.edges).length > 0) return null;
  if (removedNodes.some((id) => !current.activeNodes.includes(id))) return null;
  if (addedNodes.some((id) => current.activeNodes.includes(id))) return null;
  const activeNodes = [...current.activeNodes.filter((id) => !removedNodes.includes(id)), ...addedNodes];
  const kept = wiresMissingIn(current.edges, removedWires);
  /** True when both cards of the wire are there and its input is still free. */
  const isWireable = (wire: GraphEdge): boolean =>
    activeNodes.includes(wire.fromNode) && activeNodes.includes(wire.toNode) && !kept.some((other) => isSameInput(wire, other));
  if (!addedWires.every(isWireable)) return null;
  const edges = [...kept, ...addedWires];
  const hasLooseWire = edges.some((wire) => removedNodes.includes(wire.fromNode) || removedNodes.includes(wire.toNode));
  return hasLooseWire ? null : { edges, activeNodes };
}
