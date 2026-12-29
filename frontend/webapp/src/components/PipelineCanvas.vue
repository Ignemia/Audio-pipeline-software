<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { CANVAS_MARGIN_PX, DRAG_CLICK_GUARD_MS, WIRE_TITLE } from '../constants/canvasConstants';
import { LOCKED_NODE_TEXT } from '../constants/testEnvironment';
import type { InputPin, NodeId, NodePosition, PinId } from '../types/pipeline';
import { isNodeLocked } from '../workstation/appFacts';
import { connection } from '../workstation/connection';
import { engineHealth } from '../workstation/statePoll';
import { getAppliedMonitorNodeIds, listening, toggleGeneralMonitorNode } from '../workstation/wsAudition';
import { showToast } from '../workstation/toast';
import { nodeFaultBadgeText, nodeFaultState, nodeFaultTooltip } from '../workstation/dspHealthSummary';
import { closeContextMenu, contextMenu, openContextMenu, runMenuAction } from '../workstation/contextMenu';
import { useListener } from '../workstation/listener';
import { startPointerDrag } from '../workstation/pointerDrag';
import { liveTelemetry } from '../workstation/telemetryAge';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import { canvasScale } from '../workstation/windowLayout';
import { connectNodes, removeEdge } from '../workstation/wsGraph';
import { applyTelemetryToCard, buildCardView } from '../workstation/nodeCardStats';
import { openNodePopup } from '../workstation/wsPopup';
import {
  activeNodes,
  ALL_CANVAS_NODES,
  globalState,
  graphEdges,
  nodePositions,
  nodeStates,
  popup,
  ui,
  windowSize,
} from '../workstation/wsState';
import { layoutPositionsPayload, syncLayout } from '../workstation/settingsSave';
import {
  computeAdaptiveWireBezier,
  computePinDocks,
  normalizePin,
  pinsForLayout,
  resolveEdgeDockSides,
  tempWireTargetSide,
  type DockSide,
  isAncEdge,
  type PinDockMap,
  wiredInputPins,
} from '../workstation/wireGeometry';
import ContextMenu from './ContextMenu.vue';
import NodeCard from './NodeCard.vue';

interface WireDraw { id: string; d: string; isAnc: boolean }
interface ConnectState { fromNode: NodeId; isAnc: boolean }
interface TempWire { x1: number; y1: number; x2: number; y2: number; fromSide: DockSide; isAnc: boolean }

const svgRef = ref<SVGSVGElement | null>(null);
const containerRef = ref<HTMLElement | null>(null);
const docks = ref<PinDockMap>({});
const wires = ref<WireDraw[]>([]);
const tempWire = ref<TempWire | null>(null);
const activePin = ref<{ node: NodeId; pin: PinId } | null>(null);
const hoverPin = ref<{ node: NodeId; pin: PinId } | null>(null);
const clickConnect = ref<ConnectState | null>(null);
const draggingId = ref<NodeId | null>(null);
let resizeObs: ResizeObserver | null = null;
let drawQueued = false;
let stopActivePointer: (() => void) | null = null;

const nodePinMap = computed(() => {
  const out: Partial<Record<NodeId, PinId[]>> = {};
  for (const id of ALL_CANVAS_NODES) out[id] = pinsForLayout(NODE_CATALOG_META[id].pins);
  return out;
});
const wiredInputs = computed(() => wiredInputPins(nodePinMap.value, graphEdges.value));
const healthSummary = computed(() => engineHealth.dspHealth);
const appliedMonitor = computed(() => getAppliedMonitorNodeIds());
const cards = computed(() =>
  ALL_CANVAS_NODES.map((id) => {
    const st = nodeStates[id];
    const fault = nodeFaultState(healthSummary.value, id);
    return {
      id,
      meta: NODE_CATALOG_META[id],
      view: applyTelemetryToCard(id, buildCardView(id, st), st, liveTelemetry.value),
      fault,
      faultBadge: nodeFaultBadgeText(fault),
      faultTooltip: fault === 'ok' ? '' : nodeFaultTooltip(healthSummary.value, id),
    };
  })
);

/** The card of a node in the page. */
function nodeEl(id: NodeId): HTMLElement | null {
  return containerRef.value?.querySelector<HTMLElement>(`[data-node-id="${id}"]`) ?? null;
}

/** Where a shown card is on the screen; null for a hidden one. */
function visibleRect(id: NodeId): DOMRect | null {
  const el = nodeEl(id);
  return el && !el.classList.contains('is-hidden') ? el.getBoundingClientRect() : null;
}

/** The middle of a pin, measured from the corner of the wire layer. */
function pinCenter(id: NodeId, pin: PinId, svgRect: DOMRect): { x: number; y: number } | null {
  const el = nodeEl(id)?.querySelector<HTMLElement>(`[data-pin="${pin}"]`);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: r.left + r.width / 2 - svgRect.left, y: r.top + r.height / 2 - svgRect.top };
}

/** Put the pins on their sides and compute every wire. */
async function drawWires(): Promise<void> {
  // Behind another view every card measures zero; the size observer draws again when the graph is back.
  if (!containerRef.value?.offsetParent) return;
  docks.value = computePinDocks(nodePinMap.value, graphEdges.value, visibleRect);
  await nextTick();
  const svg = svgRef.value;
  if (!svg) return;
  const svgRect = svg.getBoundingClientRect();
  const out: WireDraw[] = [];
  for (const wire of graphEdges.value) {
    const sourceRect = visibleRect(wire.fromNode);
    const targetRect = visibleRect(wire.toNode);
    if (!sourceRect || !targetRect) continue;
    const sourcePin = normalizePin(nodePinMap.value[wire.fromNode] || [], wire.fromPin);
    const targetPin = normalizePin(nodePinMap.value[wire.toNode] || [], wire.toPin);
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

const tempPath = computed(() => {
  const dashed = tempWire.value;
  if (!dashed) return '';
  return computeAdaptiveWireBezier(dashed.x1, dashed.y1, dashed.fromSide, dashed.x2, dashed.y2, tempWireTargetSide(dashed.x2 - dashed.x1, dashed.y2 - dashed.y1));
});

/** The input pin of another node under the pointer. */
function pinFromPoint(x: number, y: number, excludeNode: NodeId): { node: NodeId; pin: PinId } | null {
  const hovered = document.elementFromPoint(x, y);
  const pinEl = hovered?.closest<HTMLElement>('.ra-pin');
  if (!pinEl) return null;
  const pin = pinEl.dataset.pin as PinId;
  const node = pinEl.closest<HTMLElement>('.ra-audio-node')?.dataset.nodeId as NodeId | undefined;
  if (!node || pin === 'pin-out' || node === excludeNode) return null;
  return { node, pin };
}

/** Draw the dashed wire from an output to the pointer. */
function updateTempWire(fromNode: NodeId, isAnc: boolean, clientX: number, clientY: number): void {
  const svg = svgRef.value;
  if (!svg) return;
  const svgRect = svg.getBoundingClientRect();
  const start = pinCenter(fromNode, 'pin-out', svgRect);
  if (!start) return;
  const side = docks.value[fromNode]?.['pin-out']?.side ?? 'right';
  tempWire.value = { x1: start.x, y1: start.y, x2: clientX - svgRect.left, y2: clientY - svgRect.top, fromSide: side, isAnc };
  hoverPin.value = pinFromPoint(clientX, clientY, fromNode);
}

/** The dashed wire follows the pointer between the two clicks. */
function onClickConnectMove(ev: PointerEvent): void {
  if (clickConnect.value) updateTempWire(clickConnect.value.fromNode, clickConnect.value.isAnc, ev.clientX, ev.clientY);
}

/** End a connection that was started by a click. */
function cancelClickConnect(): void {
  activePin.value = null;
  hoverPin.value = null;
  clickConnect.value = null;
  tempWire.value = null;
  window.removeEventListener('pointermove', onClickConnectMove);
}

/** Start a connection that the next click on a pin completes. */
function enterClickConnect(fromNode: NodeId, isAnc: boolean): void {
  cancelClickConnect();
  clickConnect.value = { fromNode, isAnc };
  activePin.value = { node: fromNode, pin: 'pin-out' };
  window.addEventListener('pointermove', onClickConnectMove);
}

/** Drag a wire off an output; a press that does not move starts or ends a click connection. */
function startWire(nodeId: NodeId, ev: PointerEvent): void {
  stopActivePointer?.();
  const isAnc = nodeId === 'anc_input';
  activePin.value = { node: nodeId, pin: 'pin-out' };
  stopActivePointer = startPointerDrag(ev, {
    /** The dashed wire follows the drag; a drag ends a connection that was started by a click. */
    onMove: (move, { hasMoved }) => {
      if (hasMoved && clickConnect.value) {
        cancelClickConnect();
        activePin.value = { node: nodeId, pin: 'pin-out' };
      }
      updateTempWire(nodeId, isAnc, move.clientX, move.clientY);
    },
    /** Connect on a pin; a press that did not move starts or ends a click connection. */
    onDrop: (up, hasMoved) => {
      hoverPin.value = null;
      if (hasMoved) {
        const target = pinFromPoint(up.clientX, up.clientY, nodeId);
        if (target) connectNodes(nodeId, 'pin-out', target.node, target.pin as InputPin);
        activePin.value = null;
        tempWire.value = null;
      } else if (clickConnect.value && clickConnect.value.fromNode === nodeId) {
        cancelClickConnect();
      } else {
        enterClickConnect(nodeId, isAnc);
      }
    },
    /** A cancelled drag leaves no dashed wire. */
    onCancel: () => {
      hoverPin.value = null;
      activePin.value = null;
      tempWire.value = null;
    },
  });
}

/** The second click of a click connection: the pressed input takes the wire. */
function finishClickConnect(nodeId: NodeId, pin: InputPin): void {
  const source = clickConnect.value?.fromNode;
  if (source && source !== nodeId) connectNodes(source, 'pin-out', nodeId, pin);
  cancelClickConnect();
}

/** Remove the wire that ends in this input. */
function disconnectInput(nodeId: NodeId, pin: PinId): void {
  const existing = graphEdges.value.find((wire) => wire.toNode === nodeId && normalizePin(nodePinMap.value[nodeId] || [], wire.toPin) === pin);
  if (existing) removeEdge(existing.id);
}

/** A press on a pin starts, completes or removes a wire. */
function onPinDown(nodeId: NodeId, pin: PinId, ev: PointerEvent): void {
  if (ev.button !== 0) return;
  ev.stopPropagation();
  if (isNodeLocked(nodeId)) showToast(LOCKED_NODE_TEXT.wire, 'error');
  else if (pin === 'pin-out') startWire(nodeId, ev);
  else if (clickConnect.value) finishClickConnect(nodeId, pin);
  else disconnectInput(nodeId, pin);
}

/** A press on a card, away from its controls, starts a drag. */
function onContainerPointerDown(ev: PointerEvent): void {
  if (ev.button !== 0) return;
  const target = ev.target as HTMLElement;
  if (target.closest('.ra-pin') || target.closest('button') || target.closest('input')) return;
  const node = target.closest<HTMLElement>('.ra-audio-node');
  if (!node) return;
  stopActivePointer?.();
  const nodeId = node.dataset.nodeId as NodeId;
  const initX = nodePositions[nodeId].x;
  const initY = nodePositions[nodeId].y;
  const scale = canvasScale.value;
  /** A card that was dragged is not opened by the click that ends the drag; a drop is saved. */
  const endCardDrag = (hasMoved: boolean, persist: boolean): void => {
    if (!hasMoved) return;
    draggingId.value = null;
    ui.justDraggedNode = true;
    window.setTimeout(() => {
      ui.justDraggedNode = false;
    }, DRAG_CLICK_GUARD_MS);
    if (persist && !connection.isHydrating) void syncLayout({ node_positions: layoutPositionsPayload() });
  };
  stopActivePointer = startPointerDrag(ev, {
    /** Move the card with the pointer. */
    onMove: (_move, { dx, dy, hasMoved }) => {
      if (!hasMoved) return;
      draggingId.value = nodeId;
      nodePositions[nodeId] = { x: Math.max(CANVAS_MARGIN_PX, initX + dx / scale.x), y: Math.max(CANVAS_MARGIN_PX, initY + dy / scale.y) };
    },
    /** A moved card stays and is saved. */
    onDrop: (_up, hasMoved) => endCardDrag(hasMoved, true),
    /** A cancelled drag is not saved. */
    onCancel: (hasMoved) => endCardDrag(hasMoved, false),
  });
}

/** A click opens the node; with Shift it goes into or out of the monitor. */
function onCardOpen(id: NodeId, shiftKey: boolean): void {
  if (clickConnect.value) return;
  if (!shiftKey) openNodePopup(id);
  else if (!ui.justDraggedNode) toggleGeneralMonitorNode(id);
}

/** Right click on a card or on the empty canvas. */
function onContextMenu(ev: MouseEvent): void {
  cancelClickConnect();
  const card = (ev.target as HTMLElement).closest<HTMLElement>('.ra-audio-node');
  openContextMenu(card ? { kind: 'node', id: card.dataset.nodeId as NodeId } : { kind: 'canvas' }, ev.clientX, ev.clientY);
}

/** Scrolling closes the menu and moves the wires. */
function onCanvasScroll(): void {
  closeContextMenu();
  scheduleDraw();
}

/** Where a card stands on the screen. */
const cardPlace = (id: NodeId): NodePosition => ({
  x: nodePositions[id].x * canvasScale.value.x,
  y: nodePositions[id].y * canvasScale.value.y,
});

/** A press beside the pins ends a click connection. */
function onDocumentPointerDown(ev: PointerEvent): void {
  if (clickConnect.value && !(ev.target as HTMLElement).closest('.ra-pin')) cancelClickConnect();
}

/** Escape ends a click connection. */
function onKey(ev: KeyboardEvent): void {
  if (ev.key === 'Escape') cancelClickConnect();
}

// The menu lies over the whole page, so it must go when the address changes without a click.
watch(activeTab, (tab) => !showsGraph(tab) && closeContextMenu());
watch([graphEdges, () => Array.from(activeNodes), nodePositions, windowSize, () => globalState.hardwareTier], scheduleDraw, { deep: true });

useListener(window, 'resize', scheduleDraw);
useListener(document, 'pointerdown', onDocumentPointerDown);
useListener(document, 'keydown', onKey);

onMounted(() => {
  resizeObs = new ResizeObserver(scheduleDraw);
  const appWin = document.getElementById('app-window');
  if (appWin) resizeObs.observe(appWin);
  if (containerRef.value?.parentElement) resizeObs.observe(containerRef.value.parentElement);
  scheduleDraw();
});

onBeforeUnmount(() => {
  stopActivePointer?.();
  resizeObs?.disconnect();
  cancelClickConnect();
});
</script>

<template>
  <main id="canvas-bg" class="ra-canvas-bg" @scroll="onCanvasScroll" @contextmenu.prevent="onContextMenu">
    <svg id="wires-svg" ref="svgRef" class="ra-wires-svg">
      <g v-for="w in wires" :key="w.id" class="ra-wire-group">
        <title>{{ WIRE_TITLE }}</title>
        <path :d="w.d" class="ra-wire-hitbox" @click.stop="removeEdge(w.id)" />
        <path :d="w.d" class="ra-wire-path" :class="{ 'ra-wire-anc': w.isAnc }" @click.stop="removeEdge(w.id)" />
      </g>
      <path v-if="tempWire" :d="tempPath" class="ra-wire-temp" :class="{ 'ra-wire-temp-anc': tempWire.isAnc }" />
    </svg>
    <div
      id="nodes-container"
      ref="containerRef"
      class="ra-nodes-flow-container"
      @pointerdown="onContainerPointerDown"
    >
      <NodeCard
        v-for="c in cards"
        :key="c.id"
        :meta="c.meta"
        :view="c.view"
        :position="cardPlace(c.id)"
        :hidden="!activeNodes.has(c.id)"
        :locked="isNodeLocked(c.id)"
        :monitored="appliedMonitor.has(c.id)"
        :selected="ui.selectedNodeId === c.id"
        :multi-selected="listening.generalMonitorCustom && !popup.nodeType && listening.generalMonitorIds.has(c.id)"
        :bypassed="Boolean(nodeStates[c.id].bypassed)"
        :dragging="draggingId === c.id"
        :fault-state="c.fault"
        :fault-badge="c.faultBadge"
        :fault-tooltip="c.faultTooltip"
        :docks="docks[c.id] ?? {}"
        :wired="wiredInputs[c.id] ?? []"
        :active-pin="activePin && activePin.node === c.id ? activePin.pin : null"
        :hover-pin="hoverPin && hoverPin.node === c.id ? hoverPin.pin : null"
        @open="(shift) => onCardOpen(c.id, shift)"
        @toggle-monitor="toggleGeneralMonitorNode"
        @pin-down="(pin, ev) => onPinDown(c.id, pin, ev)"
      />
    </div>
    <Teleport to="body">
      <ContextMenu v-if="contextMenu.target" :key="`${contextMenu.x}-${contextMenu.y}`" :items="contextMenu.items" :x="contextMenu.x" :y="contextMenu.y" @choose="runMenuAction" @close="closeContextMenu()" />
    </Teleport>
  </main>
</template>
