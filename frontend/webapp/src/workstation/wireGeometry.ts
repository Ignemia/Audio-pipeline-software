// Adaptive docking of several edges on one pin, and cable routing.
import type { GraphEdge, NodeId, NodePinLayout, PinId } from '../types/pipeline';
import { clampNumber } from '../../../shared/src/types/common.ts';
import { PIN_CONNECT_TITLE, PIN_DISCONNECT_TITLE, PIN_TITLES } from '../constants/canvasConstants.ts';

/** Side of a card a wire leaves or enters. */
export type DockSide = 'left' | 'right' | 'top' | 'bottom';

/** Where a pin sits on its card. */
export interface PinDock {
  side: DockSide;
  style: Record<string, string>;
}

/** The input pins of each node that a wire ends at. */
export function wiredInputPins(
  nodePins: Partial<Record<NodeId, PinId[]>>,
  edges: GraphEdge[]
): Partial<Record<NodeId, PinId[]>> {
  const out: Partial<Record<NodeId, PinId[]>> = {};
  for (const { toNode, toPin } of edges) {
    const pin = normalizePin(nodePins[toNode] || [], toPin);
    if (pin) (out[toNode] ??= []).push(pin);
  }
  return out;
}

/** What the tooltip of a pin says. */
export function pinTitle(nodeId: NodeId, pin: PinId, isWired: boolean): string {
  return PIN_TITLES[nodeId]?.[pin] ?? (isWired ? PIN_DISCONNECT_TITLE : PIN_CONNECT_TITLE);
}

/** The pin places of all cards. */
export type PinDockMap = Partial<Record<NodeId, Partial<Record<PinId, PinDock>>>>;

export const VERTICAL_DISPLACEMENT_THRESHOLD = 90;
export const VERTICAL_RATIO_WEIGHT = 0.38;
const MIN_CABLE_TENSION = 15;
const MAX_CABLE_TENSION = 120;
const TENSION_DISTANCE_FACTOR = 0.4;

/** True for a wire of the noise reference for the ANC filter. */
export function isAncEdge({ fromNode, toPin }: Pick<GraphEdge, 'fromNode' | 'toPin'>): boolean {
  return toPin === 'pin-in-anc' || fromNode === 'anc_input';
}

/** True for a pin that takes a wire in. */
export function isInputPin(pin: PinId): boolean {
  return pin !== 'pin-out';
}

/** The sides two cards face each other with. */
export function resolveEdgeDockSides(sourceRect: DOMRect | null, targetRect: DOMRect | null): { fromSide: DockSide; toSide: DockSide } {
  if (!sourceRect || !targetRect) return { fromSide: 'right', toSide: 'left' };
  const dx = targetRect.left + targetRect.width / 2 - (sourceRect.left + sourceRect.width / 2);
  const dy = targetRect.top + targetRect.height / 2 - (sourceRect.top + sourceRect.height / 2);
  const isVertical = Math.abs(dy) >= VERTICAL_DISPLACEMENT_THRESHOLD && Math.abs(dy) >= Math.abs(dx) * VERTICAL_RATIO_WEIGHT;
  if (isVertical) return dy > 0 ? { fromSide: 'bottom', toSide: 'top' } : { fromSide: 'top', toSide: 'bottom' };
  return dx >= 0 ? { fromSide: 'right', toSide: 'left' } : { fromSide: 'left', toSide: 'right' };
}

/** Order of pins that share a side. */
function pinPriority(pin: PinId): number {
  if (pin === 'pin-in-main') return 0;
  if (pin === 'pin-in-anc') return 1;
  return isInputPin(pin) ? 0 : 2;
}

/** Places along a side for this many pins, in percent. */
function slotsFor(count: number): number[] {
  if (count === 2) return [28, 72];
  if (count === 3) return [22, 50, 78];
  if (count > 3) return Array.from({ length: count }, (_, i) => Math.round(((i + 1) / (count + 1)) * 100));
  return [50];
}

/**
 * The pin's middle sits on the edge of the card, whatever size the style gives the pin. It is centred with
 * `translate`, not `transform`: the pin states grow it with `scale`, which then leaves the middle in place.
 */
function dockStyle(side: DockSide, pct: number): Record<string, string> {
  if (side === 'left') return { left: '0', top: `${pct}%`, translate: '-50% -50%' };
  if (side === 'right') return { right: '0', top: `${pct}%`, translate: '50% -50%' };
  if (side === 'top') return { top: '0', left: `${pct}%`, translate: '-50% -50%' };
  return { bottom: '0', left: `${pct}%`, translate: '-50% 50%' };
}

/** 'pin-in' on a node with two inputs means its main input. */
export function normalizePin(pins: PinId[], pin: PinId): PinId | null {
  if (pins.includes(pin)) return pin;
  if (pin === 'pin-in' && pins.includes('pin-in-main')) return 'pin-in-main';
  return null;
}

/** Place every pin on the side that faces its wires. */
export function computePinDocks(
  nodePins: Partial<Record<NodeId, PinId[]>>,
  edges: GraphEdge[],
  rectOf: (id: NodeId) => DOMRect | null
): PinDockMap {
  const assigned = new Map<string, DockSide>();
  for (const graphEdge of edges) {
    const sourceRect = rectOf(graphEdge.fromNode);
    const targetRect = rectOf(graphEdge.toNode);
    if (!sourceRect || !targetRect) continue;
    const fromPin = normalizePin(nodePins[graphEdge.fromNode] || [], graphEdge.fromPin);
    const toPin = normalizePin(nodePins[graphEdge.toNode] || [], graphEdge.toPin);
    if (!fromPin || !toPin) continue;
    const { fromSide, toSide } = resolveEdgeDockSides(sourceRect, targetRect);
    assigned.set(`${graphEdge.fromNode}|${fromPin}`, fromSide);
    assigned.set(`${graphEdge.toNode}|${toPin}`, toSide);
  }
  const out: PinDockMap = {};
  for (const [nodeId, pins] of Object.entries(nodePins) as Array<[NodeId, PinId[]]>) {
    const groups: Record<DockSide, PinId[]> = { left: [], right: [], top: [], bottom: [] };
    for (const pin of pins) {
      const side = assigned.get(`${nodeId}|${pin}`) || (isInputPin(pin) ? 'left' : 'right');
      groups[side].push(pin);
    }
    const nodeDocks: Partial<Record<PinId, PinDock>> = {};
    for (const side of Object.keys(groups) as DockSide[]) {
      const list = groups[side];
      if (list.length === 0) continue;
      list.sort((first, second) => pinPriority(first) - pinPriority(second));
      const slots = slotsFor(list.length);
      list.forEach((pin, idx) => {
        nodeDocks[pin] = { side, style: dockStyle(side, slots[idx]) };
      });
    }
    out[nodeId] = nodeDocks;
  }
  return out;
}

/** The SVG path of a wire between two pins. */
export function computeAdaptiveWireBezier(x1: number, y1: number, side1: DockSide, x2: number, y2: number, side2: DockSide): string {
  const dist = Math.hypot(x2 - x1, y2 - y1);
  let tension = clampNumber(dist * TENSION_DISTANCE_FACTOR, MIN_CABLE_TENSION, MAX_CABLE_TENSION);
  if (side1 === 'right' && side2 === 'left' && x2 >= x1) tension = Math.min(tension, (x2 - x1) * 0.45);
  else if (side1 === 'left' && side2 === 'right' && x1 >= x2) tension = Math.min(tension, (x1 - x2) * 0.45);
  else if (side1 === 'bottom' && side2 === 'top' && y2 >= y1) tension = Math.min(tension, (y2 - y1) * 0.45);
  else if (side1 === 'top' && side2 === 'bottom' && y1 >= y2) tension = Math.min(tension, (y1 - y2) * 0.45);
  let cp1x = x1;
  let cp1y = y1;
  let cp2x = x2;
  let cp2y = y2;
  if (side1 === 'right') cp1x += tension;
  else if (side1 === 'left') cp1x -= tension;
  else if (side1 === 'bottom') cp1y += tension;
  else if (side1 === 'top') cp1y -= tension;
  if (side2 === 'left') cp2x -= tension;
  else if (side2 === 'right') cp2x += tension;
  else if (side2 === 'top') cp2y -= tension;
  else if (side2 === 'bottom') cp2y += tension;
  /** A coordinate with one digit. */
  const coordinate = (value: number): string => value.toFixed(1);
  return `M ${coordinate(x1)} ${coordinate(y1)} C ${coordinate(cp1x)} ${coordinate(cp1y)}, ${coordinate(cp2x)} ${coordinate(cp2y)}, ${coordinate(x2)} ${coordinate(y2)}`;
}

/** Side the loose end of a wire being drawn points to. */
export function tempWireTargetSide(dx: number, dy: number): DockSide {
  if (Math.abs(dy) >= VERTICAL_DISPLACEMENT_THRESHOLD && Math.abs(dy) >= Math.abs(dx) * VERTICAL_RATIO_WEIGHT) {
    return dy > 0 ? 'top' : 'bottom';
  }
  return dx >= 0 ? 'left' : 'right';
}

/** The pins a card of this layout has. */
export function pinsForLayout(layout: NodePinLayout): PinId[] {
  if (layout === 'out') return ['pin-out'];
  if (layout === 'in') return ['pin-in'];
  if (layout === 'two-in') return ['pin-in-main', 'pin-in-anc', 'pin-out'];
  return ['pin-in', 'pin-out'];
}
