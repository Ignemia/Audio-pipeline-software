// Draws the wires of the graph: the side every pin sits on and the curve of every wire, again after each change.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, type ComputedRef, type Ref } from 'vue';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import type { NodeId, PinId } from '../types/pipeline';
import { useListener } from './listener';
import {
  computeAdaptiveWireBezier, computePinDocks, isAncEdge, normalizePin, pinsForLayout, resolveEdgeDockSides, wiredInputPins,
  type PinDockMap,
} from './wireGeometry';
import { activeNodes, ALL_CANVAS_NODES, graphEdges, nodePositions, windowSize } from './wsState';

/** One wire as the page draws it. */
export interface WireDraw { id: string; d: string; isAnc: boolean }

export interface WireDrawing {
  docks: Ref<PinDockMap>;
  wires: Ref<WireDraw[]>;
  /** The inputs of every node a wire ends at. */
  wiredInputs: ComputedRef<Partial<Record<NodeId, PinId[]>>>;
  /** The middle of a pin, measured from the corner of the wire layer. */
  pinCenter(id: NodeId, pin: PinId, svgRect: DOMRect): { x: number; y: number } | null;
  /** Draw the wires once, after the page has caught up. */
  scheduleDraw(): void;
}

/** The pins of every node. */
export const NODE_PINS: Partial<Record<NodeId, PinId[]>> = Object.fromEntries(
  ALL_CANVAS_NODES.map((id) => [id, pinsForLayout(NODE_CATALOG_META[id].pins)]),
);

/** Keep the wires between the cards in `container` drawn in the layer `svg`. */
export function useWireDrawing(container: Ref<HTMLElement | null>, svg: Ref<SVGSVGElement | null>): WireDrawing {
  const docks = ref<PinDockMap>({});
  const wires = ref<WireDraw[]>([]);
  const wiredInputs = computed(() => wiredInputPins(NODE_PINS, graphEdges.value));
  let resizeObs: ResizeObserver | null = null;
  let drawQueued = false;

  /** The card of a node in the page. */
  function nodeEl(id: NodeId): HTMLElement | null {
    return container.value?.querySelector<HTMLElement>(`[data-node-id="${id}"]`) ?? null;
  }

  /** Where a shown card is on the screen; null for a hidden one. */
  function visibleRect(id: NodeId): DOMRect | null {
    const element = nodeEl(id);
    return element && !element.classList.contains('is-hidden') ? element.getBoundingClientRect() : null;
  }

  /** The middle of a pin, measured from the corner of the wire layer. */
  function pinCenter(id: NodeId, pin: PinId, svgRect: DOMRect): { x: number; y: number } | null {
    const element = nodeEl(id)?.querySelector<HTMLElement>(`[data-pin="${pin}"]`);
    if (!element) return null;
    const pinRect = element.getBoundingClientRect();
    return { x: pinRect.left + pinRect.width / 2 - svgRect.left, y: pinRect.top + pinRect.height / 2 - svgRect.top };
  }

  /** Put the pins on their sides and compute every wire. */
  async function drawWires(): Promise<void> {
    // Behind another view every card measures zero; the size observer draws again when the graph is back.
    if (!container.value?.offsetParent) return;
    docks.value = computePinDocks(NODE_PINS, graphEdges.value, visibleRect);
    await nextTick();
    const svgRect = svg.value?.getBoundingClientRect();
    if (!svgRect) return;
    const out: WireDraw[] = [];
    for (const wire of graphEdges.value) {
      const sourceRect = visibleRect(wire.fromNode);
      const targetRect = visibleRect(wire.toNode);
      if (!sourceRect || !targetRect) continue;
      const sourcePin = normalizePin(NODE_PINS[wire.fromNode] || [], wire.fromPin);
      const targetPin = normalizePin(NODE_PINS[wire.toNode] || [], wire.toPin);
      if (!sourcePin || !targetPin) continue;
      const from = pinCenter(wire.fromNode, sourcePin, svgRect);
      const to = pinCenter(wire.toNode, targetPin, svgRect);
      if (!from || !to) continue;
      const { fromSide, toSide } = resolveEdgeDockSides(sourceRect, targetRect);
      out.push({ id: wire.id, d: computeAdaptiveWireBezier(from.x, from.y, fromSide, to.x, to.y, toSide), isAnc: isAncEdge(wire) });
    }
    wires.value = out;
  }

  /** Draw the wires once, after the page has caught up. */
  function scheduleDraw(): void {
    if (drawQueued) return;
    drawQueued = true;
    void nextTick(() => {
      drawQueued = false;
      void drawWires();
    });
  }

  watch([graphEdges, () => Array.from(activeNodes), nodePositions, windowSize], scheduleDraw, { deep: true });
  useListener(window, 'resize', scheduleDraw);
  onMounted(() => {
    resizeObs = new ResizeObserver(scheduleDraw);
    const appWin = document.getElementById('ra-app-window');
    if (appWin) resizeObs.observe(appWin);
    if (container.value?.parentElement) resizeObs.observe(container.value.parentElement);
    scheduleDraw();
  });
  onBeforeUnmount(() => resizeObs?.disconnect());

  return { docks, wires, wiredInputs, pinCenter, scheduleDraw };
}
