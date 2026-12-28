<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { CANVAS_MARGIN_PX, DRAG_CLICK_GUARD_MS, DRAG_THRESHOLD_PX } from '../constants/canvasConstants';
import type { GraphEdge, NodeId, NodePosition } from '../types/pipeline';
import { getAppliedMonitorNodeIds, toggleGeneralMonitorNode } from '../workstation/wsAudition';
import { showToast } from '../workstation/wsBridge';
import { nodeFaultBadgeText, nodeFaultState, nodeFaultTooltip, summarizeDspHealth } from '../workstation/dspHealthSummary';
import { closeContextMenu, contextMenu, openContextMenu, runMenuAction } from '../workstation/contextMenu';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import { canvasScale } from '../workstation/windowLayout';
import { connectNodes, removeEdge } from '../workstation/wsGraph';
import { applyTelemetryToCard, buildCardView } from '../workstation/nodeCardStats';
import { openNodePopup } from '../workstation/wsPopup';
import {
  activeNodes,
  ALL_CANVAS_NODES,
  bridge,
  globalState,
  graphEdges,
  isNodeLocked,
  nodePositions,
  nodeStates,
  popup,
  ui,
  windowSize,
} from '../workstation/wsState';
import { layoutPositionsPayload, syncLayout } from '../workstation/wsSync';
import {
  computeAdaptiveWireBezier,
  computePinDocks,
  normalizePin,
  pinsForLayout,
  resolveEdgeDockSides,
  tempWireTargetSide,
  type DockSide,
  type PinClass,
  type PinDockMap,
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
const activePin = ref<{ node: NodeId; pin: PinClass } | null>(null);
const hoverPin = ref<{ node: NodeId; pin: PinClass } | null>(null);
const clickConnect = ref<ConnectState | null>(null);
const draggingId = ref<NodeId | null>(null);
let resizeObs: ResizeObserver | null = null;
let drawQueued = false;
let stopActivePointer: (() => void) | null = null;

const nodePinMap = computed(() => {
  const out: Partial<Record<NodeId, PinClass[]>> = {};
  for (const id of ALL_CANVAS_NODES) out[id] = pinsForLayout(NODE_CATALOG_META[id].pins);
  return out;
});
const healthSummary = computed(() => summarizeDspHealth(bridge.latestDspHealth, bridge.latestDspErrors));
const appliedMonitor = computed(() => getAppliedMonitorNodeIds());
const cards = computed(() =>
  ALL_CANVAS_NODES.map((id) => {
    const st = nodeStates[id];
    const fault = nodeFaultState(healthSummary.value, id);
    return {
      id,
      meta: NODE_CATALOG_META[id],
      view: applyTelemetryToCard(id, buildCardView(id, st), st, bridge.latestTelemetry),
      fault,
      faultBadge: nodeFaultBadgeText(fault),
      faultTooltip: fault === 'ok' ? '' : nodeFaultTooltip(healthSummary.value, id),
    };
  })
);

function nodeEl(id: NodeId): HTMLElement | null {
  return containerRef.value?.querySelector<HTMLElement>(`[data-node-id="${id}"]`) ?? null;
}

function visibleRect(id: NodeId): DOMRect | null {
  const el = nodeEl(id);
  return el && !el.classList.contains('is-hidden') ? el.getBoundingClientRect() : null;
}

function pinCenter(id: NodeId, pin: PinClass, svgRect: DOMRect): { x: number; y: number } | null {
  const el = nodeEl(id)?.querySelector<HTMLElement>(`[data-pin="${pin}"]`);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: r.left + r.width / 2 - svgRect.left, y: r.top + r.height / 2 - svgRect.top };
}

async function drawWires(): Promise<void> {
  // Behind another view every card measures zero; the size observer draws again when the graph is back.
  if (!containerRef.value?.offsetParent) return;
  docks.value = computePinDocks(nodePinMap.value, graphEdges.value, visibleRect);
  await nextTick();
  const svg = svgRef.value;
  if (!svg) return;
  const svgRect = svg.getBoundingClientRect();
  const out: WireDraw[] = [];
  for (const e of graphEdges.value) {
    const r1 = visibleRect(e.fromNode);
    const r2 = visibleRect(e.toNode);
    if (!r1 || !r2) continue;
    const fp = normalizePin(nodePinMap.value[e.fromNode] || [], e.fromPin as PinClass);
    const tp = normalizePin(nodePinMap.value[e.toNode] || [], e.toPin);
    if (!fp || !tp) continue;
    const p1 = pinCenter(e.fromNode, fp, svgRect);
    const p2 = pinCenter(e.toNode, tp, svgRect);
    if (!p1 || !p2) continue;
    const { fromSide, toSide } = resolveEdgeDockSides(r1, r2);
    out.push({ id: e.id, d: computeAdaptiveWireBezier(p1.x, p1.y, fromSide, p2.x, p2.y, toSide), isAnc: Boolean(e.isAnc) });
  }
  wires.value = out;
}

function scheduleDraw(): void {
  if (drawQueued) return;
  drawQueued = true;
  void nextTick(() => {
    drawQueued = false;
    void drawWires();
  });
}

const tempPath = computed(() => {
  const t = tempWire.value;
  if (!t) return '';
  return computeAdaptiveWireBezier(t.x1, t.y1, t.fromSide, t.x2, t.y2, tempWireTargetSide(t.x2 - t.x1, t.y2 - t.y1));
});

function pinFromPoint(x: number, y: number, excludeNode: NodeId): { node: NodeId; pin: PinClass } | null {
  const hovered = document.elementFromPoint(x, y);
  const pinEl = hovered?.closest<HTMLElement>('.ra-pin');
  if (!pinEl) return null;
  const pin = pinEl.dataset.pin as PinClass;
  const node = pinEl.closest<HTMLElement>('.ra-audio-node')?.dataset.nodeId as NodeId | undefined;
  if (!node || pin === 'pin-out' || node === excludeNode) return null;
  return { node, pin };
}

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

function onClickConnectMove(ev: PointerEvent): void {
  if (clickConnect.value) updateTempWire(clickConnect.value.fromNode, clickConnect.value.isAnc, ev.clientX, ev.clientY);
}

function cancelClickConnect(): void {
  activePin.value = null;
  hoverPin.value = null;
  clickConnect.value = null;
  tempWire.value = null;
  window.removeEventListener('pointermove', onClickConnectMove);
}

function enterClickConnect(fromNode: NodeId, isAnc: boolean): void {
  cancelClickConnect();
  clickConnect.value = { fromNode, isAnc };
  activePin.value = { node: fromNode, pin: 'pin-out' };
  window.addEventListener('pointermove', onClickConnectMove);
}

function onPinDown(nodeId: NodeId, pin: PinClass, ev: PointerEvent): void {
  if (ev.button !== 0) return;
  ev.stopPropagation();
  if (isNodeLocked(nodeId)) {
    showToast('Cannot wire a filter that is not implemented yet.', 'error');
    return;
  }
  if (pin === 'pin-out') {
    stopActivePointer?.();
    const isAnc = nodeId === 'anc_input';
    const startX = ev.clientX;
    const startY = ev.clientY;
    let hasMoved = false;
    activePin.value = { node: nodeId, pin };
    const onMove = (m: PointerEvent): void => {
      if (!hasMoved && Math.hypot(m.clientX - startX, m.clientY - startY) > DRAG_THRESHOLD_PX) hasMoved = true;
      updateTempWire(nodeId, isAnc, m.clientX, m.clientY);
    };
    const cleanup = (): void => {
      stopActivePointer = null;
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
      hoverPin.value = null;
    };
    const onCancel = (): void => {
      cleanup();
      activePin.value = null;
      tempWire.value = null;
    };
    const onUp = (u: PointerEvent): void => {
      cleanup();
      if (hasMoved) {
        const target = pinFromPoint(u.clientX, u.clientY, nodeId);
        if (target) connectNodes(nodeId, 'pin-out', target.node, target.pin as GraphEdge['toPin']);
        activePin.value = null;
        tempWire.value = null;
      } else if (clickConnect.value && clickConnect.value.fromNode === nodeId) {
        cancelClickConnect();
      } else {
        enterClickConnect(nodeId, isAnc);
      }
    };
    stopActivePointer = onCancel;
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onCancel);
    return;
  }
  if (clickConnect.value) {
    if (nodeId !== clickConnect.value.fromNode) connectNodes(clickConnect.value.fromNode, 'pin-out', nodeId, pin as GraphEdge['toPin']);
    cancelClickConnect();
    return;
  }
  const existing = graphEdges.value.find((e) => e.toNode === nodeId && normalizePin(nodePinMap.value[nodeId] || [], e.toPin) === pin);
  if (existing) removeEdge(existing.id);
}

function onContainerPointerDown(ev: PointerEvent): void {
  if (ev.button !== 0) return;
  const target = ev.target as HTMLElement;
  if (target.closest('.ra-pin') || target.closest('button') || target.closest('input')) return;
  const node = target.closest<HTMLElement>('.ra-audio-node');
  if (!node) return;
  stopActivePointer?.();
  const nodeId = node.dataset.nodeId as NodeId;
  const startX = ev.clientX;
  const startY = ev.clientY;
  const initX = nodePositions[nodeId].x;
  const initY = nodePositions[nodeId].y;
  const scale = canvasScale.value;
  let hasMoved = false;
  const onMove = (m: PointerEvent): void => {
    const dx = m.clientX - startX;
    const dy = m.clientY - startY;
    if (!hasMoved && Math.hypot(dx, dy) > DRAG_THRESHOLD_PX) {
      hasMoved = true;
      draggingId.value = nodeId;
    }
    if (hasMoved) nodePositions[nodeId] = { x: Math.max(CANVAS_MARGIN_PX, initX + dx / scale.x), y: Math.max(CANVAS_MARGIN_PX, initY + dy / scale.y) };
  };
  const cleanup = (persist: boolean): void => {
    stopActivePointer = null;
    window.removeEventListener('pointermove', onMove);
    window.removeEventListener('pointerup', onUp);
    window.removeEventListener('pointercancel', onCancel);
    if (!hasMoved) return;
    draggingId.value = null;
    ui.justDraggedNode = true;
    window.setTimeout(() => {
      ui.justDraggedNode = false;
    }, DRAG_CLICK_GUARD_MS);
    if (persist && !bridge.isHydrating) void syncLayout({ node_positions: layoutPositionsPayload() });
  };
  const onUp = (): void => cleanup(true);
  const onCancel = (): void => cleanup(false);
  stopActivePointer = onCancel;
  window.addEventListener('pointermove', onMove);
  window.addEventListener('pointerup', onUp);
  window.addEventListener('pointercancel', onCancel);
}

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

function onCanvasScroll(): void {
  closeContextMenu();
  scheduleDraw();
}

/** Where a card stands on the screen. */
const cardPlace = (id: NodeId): NodePosition => ({
  x: nodePositions[id].x * canvasScale.value.x,
  y: nodePositions[id].y * canvasScale.value.y,
});

function onDocumentPointerDown(ev: PointerEvent): void {
  if (clickConnect.value && !(ev.target as HTMLElement).closest('.ra-pin')) cancelClickConnect();
}

function onKey(ev: KeyboardEvent): void {
  if (ev.key === 'Escape') cancelClickConnect();
}

// The menu lies over the whole page, so it must go when the address changes without a click.
watch(activeTab, (tab) => !showsGraph(tab) && closeContextMenu());
watch([graphEdges, () => Array.from(activeNodes), nodePositions, windowSize, () => globalState.hardwareTier], scheduleDraw, { deep: true });

onMounted(() => {
  window.addEventListener('resize', scheduleDraw);
  document.addEventListener('pointerdown', onDocumentPointerDown);
  document.addEventListener('keydown', onKey);
  resizeObs = new ResizeObserver(scheduleDraw);
  const appWin = document.getElementById('app-window');
  if (appWin) resizeObs.observe(appWin);
  if (containerRef.value?.parentElement) resizeObs.observe(containerRef.value.parentElement);
  scheduleDraw();
});

onBeforeUnmount(() => {
  stopActivePointer?.();
  window.removeEventListener('resize', scheduleDraw);
  document.removeEventListener('pointerdown', onDocumentPointerDown);
  document.removeEventListener('keydown', onKey);
  resizeObs?.disconnect();
  cancelClickConnect();
});
</script>

<template>
  <main id="canvas-bg" class="ra-canvas-bg" @scroll="onCanvasScroll" @contextmenu.prevent="onContextMenu">
    <svg id="wires-svg" ref="svgRef" class="ra-wires-svg">
      <g v-for="w in wires" :key="w.id" class="ra-wire-group" title="Click wire to disconnect">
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
        :multi-selected="bridge.generalMonitorCustom && !popup.nodeType && bridge.generalMonitorIds.has(c.id)"
        :bypassed="Boolean(nodeStates[c.id].bypassed)"
        :dragging="draggingId === c.id"
        :fault-state="c.fault"
        :fault-badge="c.faultBadge"
        :fault-tooltip="c.faultTooltip"
        :docks="docks[c.id] ?? {}"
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
