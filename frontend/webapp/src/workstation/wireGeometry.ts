// Port of the legacy adaptive multi-edge pin docking and cable routing system.
import type { GraphEdge, NodeId } from '../types/pipeline';

export type DockSide = 'left' | 'right' | 'top' | 'bottom';
export type PinClass = 'pin-in' | 'pin-in-main' | 'pin-in-anc' | 'pin-out';

export interface PinDock {
  side: DockSide;
  style: Record<string, string>;
}

export type PinDockMap = Partial<Record<NodeId, Partial<Record<PinClass, PinDock>>>>;

export const VERTICAL_DISPLACEMENT_THRESHOLD = 90;
export const VERTICAL_RATIO_WEIGHT = 0.38;
const MIN_CABLE_TENSION = 15;
const MAX_CABLE_TENSION = 120;
const TENSION_DISTANCE_FACTOR = 0.4;

export function isInputPin(pin: PinClass): boolean {
  return pin !== 'pin-out';
}

export function resolveEdgeDockSides(r1: DOMRect | null, r2: DOMRect | null): { fromSide: DockSide; toSide: DockSide } {
  if (!r1 || !r2) return { fromSide: 'right', toSide: 'left' };
  const dx = r2.left + r2.width / 2 - (r1.left + r1.width / 2);
  const dy = r2.top + r2.height / 2 - (r1.top + r1.height / 2);
  const isVertical = Math.abs(dy) >= VERTICAL_DISPLACEMENT_THRESHOLD && Math.abs(dy) >= Math.abs(dx) * VERTICAL_RATIO_WEIGHT;
  if (isVertical) return dy > 0 ? { fromSide: 'bottom', toSide: 'top' } : { fromSide: 'top', toSide: 'bottom' };
  return dx >= 0 ? { fromSide: 'right', toSide: 'left' } : { fromSide: 'left', toSide: 'right' };
}

function pinPriority(pin: PinClass): number {
  if (pin === 'pin-in-main') return 0;
  if (pin === 'pin-in-anc') return 1;
  return isInputPin(pin) ? 0 : 2;
}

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

// Legacy querySelector('.pin-in') on a 2-in node resolves to the main input element.
export function normalizePin(pins: PinClass[], pin: PinClass): PinClass | null {
  if (pins.includes(pin)) return pin;
  if (pin === 'pin-in' && pins.includes('pin-in-main')) return 'pin-in-main';
  return null;
}

export function computePinDocks(
  nodePins: Partial<Record<NodeId, PinClass[]>>,
  edges: GraphEdge[],
  rectOf: (id: NodeId) => DOMRect | null
): PinDockMap {
  const assigned = new Map<string, DockSide>();
  for (const e of edges) {
    const r1 = rectOf(e.fromNode);
    const r2 = rectOf(e.toNode);
    if (!r1 || !r2) continue;
    const fromPin = normalizePin(nodePins[e.fromNode] || [], e.fromPin as PinClass);
    const toPin = normalizePin(nodePins[e.toNode] || [], e.toPin);
    if (!fromPin || !toPin) continue;
    const { fromSide, toSide } = resolveEdgeDockSides(r1, r2);
    assigned.set(`${e.fromNode}|${fromPin}`, fromSide);
    assigned.set(`${e.toNode}|${toPin}`, toSide);
  }
  const out: PinDockMap = {};
  for (const [nodeId, pins] of Object.entries(nodePins) as Array<[NodeId, PinClass[]]>) {
    const groups: Record<DockSide, PinClass[]> = { left: [], right: [], top: [], bottom: [] };
    for (const pin of pins) {
      const side = assigned.get(`${nodeId}|${pin}`) || (isInputPin(pin) ? 'left' : 'right');
      groups[side].push(pin);
    }
    const nodeDocks: Partial<Record<PinClass, PinDock>> = {};
    for (const side of Object.keys(groups) as DockSide[]) {
      const list = groups[side];
      if (list.length === 0) continue;
      list.sort((a, b) => pinPriority(a) - pinPriority(b));
      const slots = slotsFor(list.length);
      list.forEach((pin, idx) => {
        nodeDocks[pin] = { side, style: dockStyle(side, slots[idx]) };
      });
    }
    out[nodeId] = nodeDocks;
  }
  return out;
}

export function computeAdaptiveWireBezier(x1: number, y1: number, side1: DockSide, x2: number, y2: number, side2: DockSide): string {
  const dist = Math.hypot(x2 - x1, y2 - y1);
  let tension = Math.min(Math.max(dist * TENSION_DISTANCE_FACTOR, MIN_CABLE_TENSION), MAX_CABLE_TENSION);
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
  const f = (n: number): string => n.toFixed(1);
  return `M ${f(x1)} ${f(y1)} C ${f(cp1x)} ${f(cp1y)}, ${f(cp2x)} ${f(cp2y)}, ${f(x2)} ${f(y2)}`;
}

export function tempWireTargetSide(dx: number, dy: number): DockSide {
  if (Math.abs(dy) >= VERTICAL_DISPLACEMENT_THRESHOLD && Math.abs(dy) >= Math.abs(dx) * VERTICAL_RATIO_WEIGHT) {
    return dy > 0 ? 'top' : 'bottom';
  }
  return dx >= 0 ? 'left' : 'right';
}

export function pinsForLayout(layout: string): PinClass[] {
  if (layout === 'out') return ['pin-out'];
  if (layout === 'in') return ['pin-in'];
  if (layout === 'two-in') return ['pin-in-main', 'pin-in-anc', 'pin-out'];
  return ['pin-in', 'pin-out'];
}
