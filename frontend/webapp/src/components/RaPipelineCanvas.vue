<script setup lang="ts">
// The graph: the cards of the nodes and the wires between them.
import { computed, onBeforeUnmount, ref } from 'vue';
import { WIRE_TITLE } from '../constants/canvasConstants';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import type { NodeId, NodePosition } from '../types/pipeline';
import { isNodeLocked } from '../workstation/appFacts';
import { openContextMenu } from '../workstation/contextMenu';
import { nodeFaultBadgeText, nodeFaultState, nodeFaultTooltip } from '../workstation/dspHealthSummary';
import { applyTelemetryToCard, buildCardView } from '../workstation/nodeCardStats';
import { createDragSlot } from '../workstation/pointerDrag';
import { engineHealth } from '../workstation/statePoll';
import { liveTelemetry } from '../workstation/telemetryAge';
import { useCardDrag } from '../workstation/useCardDrag';
import { useWireConnect } from '../workstation/useWireConnect';
import { useWireDrawing } from '../workstation/useWireDrawing';
import { canvasScale } from '../workstation/windowLayout';
import { getAppliedMonitorNodeIds, toggleGeneralMonitorNode } from '../workstation/wsAudition';
import { removeEdge } from '../workstation/wsGraph';
import { openNodePopup } from '../workstation/wsPopup';
import { activeNodes, ALL_CANVAS_NODES, nodePositions, nodeStates, ui } from '../workstation/wsState';
import RaGraphContextMenu from './RaGraphContextMenu.vue';
import RaNodeCard from './RaNodeCard.vue';

const svgRef = ref<SVGSVGElement | null>(null);
const containerRef = ref<HTMLElement | null>(null);
const drag = createDragSlot();
const drawing = useWireDrawing(containerRef, svgRef);
const { docks, wires, wiredInputs, scheduleDraw } = drawing;
const { tempWire, tempPath, activePin, hoverPin, isConnecting, onPinDown, cancelClickConnect } = useWireConnect(svgRef, drawing, drag);
const { draggingId, onPointerDown } = useCardDrag(drag);

const healthSummary = computed(() => engineHealth.dspHealth);
const appliedMonitor = computed(() => getAppliedMonitorNodeIds());
const cards = computed(() =>
  ALL_CANVAS_NODES.map((id) => {
    const nodeState = nodeStates[id];
    const fault = nodeFaultState(healthSummary.value, id);
    return {
      id,
      meta: NODE_CATALOG_META[id],
      view: applyTelemetryToCard(id, buildCardView(id, nodeState), nodeState, liveTelemetry.value),
      fault,
      faultBadge: nodeFaultBadgeText(fault),
      faultTooltip: fault === 'ok' ? '' : nodeFaultTooltip(healthSummary.value, id),
    };
  })
);

/** A click opens the node; with Shift it goes into or out of the monitor. */
function onCardOpen(id: NodeId, shiftKey: boolean): void {
  if (isConnecting.value) return;
  if (!shiftKey) openNodePopup(id);
  else if (!ui.justDraggedNode) toggleGeneralMonitorNode(id);
}

/** Right click on a card or on the empty canvas. */
function onContextMenu(ev: MouseEvent): void {
  cancelClickConnect();
  const card = (ev.target as HTMLElement).closest<HTMLElement>('.ra-node');
  openContextMenu(card ? { kind: 'node', id: card.dataset.nodeId as NodeId } : { kind: 'canvas' }, ev.clientX, ev.clientY);
}

let hadStartedWire = false; // when a wire was pressed

/** Note whether the press on a wire only ends a connection that was started by a click. */
function onWirePress(): void {
  hadStartedWire = isConnecting.value;
}

/** A click on a wire removes it. */
function onWireClick(wireId: string): void {
  if (!hadStartedWire) removeEdge(wireId);
}

/** Where a card stands on the screen. */
const cardPlace = (id: NodeId): NodePosition => ({
  x: nodePositions[id].x * canvasScale.value.x,
  y: nodePositions[id].y * canvasScale.value.y,
});

onBeforeUnmount(drag.stop);
</script>

<template>
  <main id="ra-canvas-bg" class="ra-graph__canvas" @scroll="scheduleDraw" @contextmenu.prevent="onContextMenu">
    <svg id="ra-wires-svg" ref="svgRef" class="ra-wires">
      <g v-for="wire in wires" :key="wire.id" class="ra-wires__group" @pointerdown="onWirePress" @click.stop="onWireClick(wire.id)">
        <title>{{ WIRE_TITLE }}</title>
        <path :d="wire.d" class="ra-wires__hitbox" />
        <path :d="wire.d" class="ra-wires__path" :class="{ 'ra-wires__path--anc': wire.isAnc }" />
      </g>
      <path v-if="tempWire" :d="tempPath" class="ra-wires__temp" :class="{ 'ra-wires__temp--anc': tempWire.isAnc }" />
    </svg>
    <div
      id="ra-nodes-container"
      ref="containerRef"
      class="ra-graph__nodes"
      @pointerdown="onPointerDown"
    >
      <RaNodeCard
        v-for="card in cards"
        :key="card.id"
        :meta="card.meta"
        :view="card.view"
        :position="cardPlace(card.id)"
        :hidden="!activeNodes.has(card.id)"
        :locked="isNodeLocked(card.id)"
        :monitored="appliedMonitor.has(card.id)"
        :selected="ui.selectedNodeId === card.id"
        :bypassed="Boolean(nodeStates[card.id].bypassed)"
        :dragging="draggingId === card.id"
        :fault-state="card.fault"
        :fault-badge="card.faultBadge"
        :fault-tooltip="card.faultTooltip"
        :docks="docks[card.id] ?? {}"
        :wired="wiredInputs[card.id] ?? []"
        :active-pin="activePin && activePin.node === card.id ? activePin.pin : null"
        :hover-pin="hoverPin && hoverPin.node === card.id ? hoverPin.pin : null"
        @open="(shift) => onCardOpen(card.id, shift)"
        @toggle-monitor="toggleGeneralMonitorNode"
        @pin-down="(pin, ev) => onPinDown(card.id, pin, ev)"
      />
    </div>
    <RaGraphContextMenu />
  </main>
</template>
