<script setup lang="ts">
import { computed, nextTick, ref, shallowRef } from 'vue';
import type { DecodedClass, DecodedEdge, ModuleEntry } from '../types/deck';
import RaAppGraphDrawing from './RaAppGraphDrawing.vue';
import { buildAppGraph } from './appGraphLayout';
import { isHiddenModule } from './moduleCanvasLayout';
import RaPanZoomCanvas from './RaPanZoomCanvas.vue';

const props = defineProps<{
  columns: string[];
  modules: ModuleEntry[];
  classes: DecodedClass[];
  edges: DecodedEdge[];
}>();

const emit = defineEmits<{
  (e: 'open-class', classId: string): void;
}>();

const canvas = ref<InstanceType<typeof RaPanZoomCanvas> | null>(null);
const moduleNames = computed(() => props.modules.filter((mod) => !isHiddenModule(mod)).map((mod) => mod.module));
const classCount = computed(() => props.modules.reduce((sum, mod) => sum + mod.class_count, 0));
const expanded = shallowRef<ReadonlySet<string>>(new Set(moduleNames.value));

/** Worked out again only when a module opens or closes, not while the view moves. */
const graph = computed(() =>
  buildAppGraph(props.columns, props.modules, props.classes, props.edges, expanded.value)
);

/** True when the click that is being handled ended a drag of the canvas. */
function wasDrag(): boolean {
  return canvas.value?.wasDrag() ?? false;
}

/** Open or close a module, unless the click only ended a drag. */
function toggle(name: string): void {
  if (wasDrag()) return;
  const next = new Set(expanded.value);
  if (!next.delete(name)) next.add(name);
  expanded.value = next;
}

/** Open or close every module and show the whole graph. */
function setAllExpanded(open: boolean): void {
  expanded.value = new Set(open ? moduleNames.value : []);
  void nextTick(() => canvas.value?.fitTo(graph.value.bounds));
}

/** Go to the page of a class, unless the click only ended a drag. */
function openClass(classId: string): void {
  if (!wasDrag()) emit('open-class', classId);
}
</script>

<template>
  <section class="ra-modcanvas ra-appgraph">
    <div class="ra-modcanvas__toolbar">
      <strong>Whole application</strong>
      <span class="ra-text-dim">
        {{ classCount }} classes in {{ moduleNames.length }} modules · drag to pan · scroll to zoom · click a class to see its flowcharts, a module name to close or open it
      </span>
      <span class="ra-modcanvas__spacer" />
      <button type="button" class="ra-btn ra-btn--sm" @click="setAllExpanded(true)">Expand all</button>
      <button type="button" class="ra-btn ra-btn--sm" @click="setAllExpanded(false)">Collapse all</button>
    </div>
    <RaPanZoomCanvas
      ref="canvas"
      class="ra-panzoom--fill"
      svg-class="ra-modcanvas__svg"
      label="All classes of the application and their relations"
      :content="graph.bounds"
      start-fitted
    >
      <RaAppGraphDrawing :graph="graph" @toggle="toggle" @open-class="openClass" />
    </RaPanZoomCanvas>
    <div class="ra-modcanvas__legend ra-text-dim">
      Grey line = uses, blue line = builds on (inherits) · point at a class or module: orange = what it uses, blue = what uses it
    </div>
  </section>
</template>
