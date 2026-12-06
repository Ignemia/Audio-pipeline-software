<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { ALL_CANVAS_NODES, NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { computeAdaptiveWireBezier } from '../composables/usePinWiring';
import type { DspHealthState, GraphEdge, NodeId, NodePositionMap, NodeStateMap } from '../types/pipeline';
import NodeCard from './NodeCard.vue';

const props = defineProps<{
  nodeStates: NodeStateMap;
  positions: NodePositionMap;
  activeNodes: Set<NodeId>;
  edges: GraphEdge[];
  dspHealth: DspHealthState | null;
  telemetry: Record<string, Record<string, unknown>>;
  auditionSelectedIds: string[];
  isNodeLocked: (id: NodeId) => boolean;
}>();

const emit = defineEmits<{
  (e: 'open-modal', id: NodeId): void;
  (e: 'toggle-monitor', id: NodeId): void;
  (e: 'add-node', id: NodeId): void;
  (e: 'connect-nodes', fromId: NodeId, toId: NodeId, toPin: 'pin-in' | 'pin-in-main' | 'pin-in-anc'): void;
  (e: 'remove-edge', edgeId: string): void;
  (e: 'layout-changed'): void;
  (e: 'reset-wiring'): void;
  (e: 'open-global'): void;
}>();

const canvasBgRef = ref<HTMLElement | null>(null);
const dropupOpen = ref(false);
const draggingNode = ref<{ id: NodeId; startX: number; startY: number; origX: number; origY: number; moved: boolean } | null>(null);
const wiringFrom = ref<{ id: NodeId; startX: number; startY: number; curX: number; curY: number } | null>(null);

const orderedMeta = computed(() => ALL_CANVAS_NODES.map((id) => NODE_CATALOG_META[id]));
const inactiveNodes = computed(() => orderedMeta.value.filter((m) => !props.activeNodes.has(m.id)));
const visibleEdges = computed(() =>
  props.edges.filter((e) => props.activeNodes.has(e.fromNode) && props.activeNodes.has(e.toNode))
);

function getFaultStatus(id: NodeId): 'ok' | 'fault' | 'auto_bypass' {
  if (!props.dspHealth) return 'ok';
  if (props.dspHealth.bypassed_nodes.includes(id)) return 'auto_bypass';
  if (props.dspHealth.faulted_nodes.includes(id)) return 'fault';
  return 'ok';
}

function onStartDrag(id: NodeId, ev: MouseEvent): void {
  if (ev.button !== 0 || (ev.target as HTMLElement)?.closest('button, .ra-node-pin')) return;
  draggingNode.value = { id, startX: ev.clientX, startY: ev.clientY, origX: props.positions[id].x, origY: props.positions[id].y, moved: false };
}

function onOpenNode(id: NodeId): void {
  if (draggingNode.value?.moved) return;
  emit('open-modal', id);
}

function onPinDown(id: NodeId, _pin: string, ev: MouseEvent): void {
  const rect = canvasBgRef.value?.getBoundingClientRect();
  if (!rect) return;
  const x = ev.clientX - rect.left + (canvasBgRef.value?.scrollLeft ?? 0);
  const y = ev.clientY - rect.top + (canvasBgRef.value?.scrollTop ?? 0);
  wiringFrom.value = { id, startX: x, startY: y, curX: x, curY: y };
}

function onPinUp(toId: NodeId, toPin: string): void {
  if (!wiringFrom.value) return;
  if (wiringFrom.value.id !== toId) {
    emit('connect-nodes', wiringFrom.value.id, toId, toPin as 'pin-in' | 'pin-in-main' | 'pin-in-anc');
  }
  wiringFrom.value = null;
}

function onMouseMove(ev: MouseEvent): void {
  if (draggingNode.value) {
    const dx = ev.clientX - draggingNode.value.startX;
    const dy = ev.clientY - draggingNode.value.startY;
    if (Math.hypot(dx, dy) > 4) draggingNode.value.moved = true;
    props.positions[draggingNode.value.id] = {
      x: Math.max(8, draggingNode.value.origX + dx),
      y: Math.max(56, draggingNode.value.origY + dy),
    };
  }
  if (wiringFrom.value && canvasBgRef.value) {
    const rect = canvasBgRef.value.getBoundingClientRect();
    wiringFrom.value.curX = ev.clientX - rect.left + canvasBgRef.value.scrollLeft;
    wiringFrom.value.curY = ev.clientY - rect.top + canvasBgRef.value.scrollTop;
  }
}

function onMouseUp(): void {
  if (draggingNode.value) {
    const wasMoved = draggingNode.value.moved;
    window.setTimeout(() => { draggingNode.value = null; }, 0);
    if (wasMoved) emit('layout-changed');
  }
  wiringFrom.value = null;
}

onMounted(() => {
  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('mouseup', onMouseUp);
});

onBeforeUnmount(() => {
  window.removeEventListener('mousemove', onMouseMove);
  window.removeEventListener('mouseup', onMouseUp);
});
</script>

<template>
  <main id="canvas-bg" ref="canvasBgRef" class="ra-canvas-bg">
    <svg id="wires-svg" class="ra-wires-svg">
      <path
        v-for="edge in visibleEdges"
        :key="edge.id"
        class="ra-wire-path"
        :class="{ 'is-anc': edge.isAnc }"
        :d="computeAdaptiveWireBezier(edge, positions)"
        @click="emit('remove-edge', edge.id)"
      />
      <line
        v-if="wiringFrom"
        :x1="wiringFrom.startX"
        :y1="wiringFrom.startY"
        :x2="wiringFrom.curX"
        :y2="wiringFrom.curY"
        stroke="#38bdf8"
        stroke-width="2.5"
        stroke-dasharray="6 3"
      />
    </svg>

    <div id="nodes-container" class="ra-nodes-flow">
      <NodeCard
        v-for="meta in orderedMeta"
        :key="meta.id"
        :meta="meta"
        :state="nodeStates[meta.id]"
        :position="positions[meta.id]"
        :hidden="!activeNodes.has(meta.id)"
        :locked="isNodeLocked(meta.id)"
        :monitored="auditionSelectedIds.includes(meta.id)"
        :fault-status="getFaultStatus(meta.id)"
        :telemetry="telemetry[meta.id]"
        @open-modal="onOpenNode"
        @toggle-monitor="emit('toggle-monitor', $event)"
        @start-drag="onStartDrag"
        @pin-down="onPinDown"
        @pin-up="onPinUp"
      />
    </div>

    <div id="add-node-wrapper" class="ra-add-node-bar">
      <button id="btn-add-node" type="button" class="ra-btn ra-btn--primary" @click="dropupOpen = !dropupOpen">
        + Add Filter
      </button>
      <div v-if="dropupOpen" id="node-dropup-menu" class="ra-dropup-menu">
        <button
          v-for="meta in inactiveNodes"
          :key="meta.id"
          type="button"
          class="ra-dropup-item"
          :disabled="isNodeLocked(meta.id)"
          @click="!isNodeLocked(meta.id) && (emit('add-node', meta.id), (dropupOpen = false))"
        >
          <span>{{ meta.title }}</span>
          <span class="ra-text-dim">{{ isNodeLocked(meta.id) ? 'LOCKED' : '+' }}</span>
        </button>
        <div v-if="inactiveNodes.length === 0" class="ra-text-dim">All pipeline nodes active</div>
        <button type="button" class="ra-btn ra-btn--sm" style="margin-top: 4px" @click="emit('reset-wiring'); dropupOpen = false">
          Reset Default Wiring
        </button>
      </div>
    </div>

    <button type="button" class="ra-btn-cogwheel" title="Global Settings & Presets" @click="emit('open-global')">
      ⚙️
    </button>
  </main>
</template>
