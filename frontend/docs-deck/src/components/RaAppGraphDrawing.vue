<script setup lang="ts">
import { computed, onDeactivated, ref } from 'vue';
import type { AppGraph, AppLink } from './appGraphLayout';
import RaModuleNodeBox from './RaModuleNodeBox.vue';
import type { ModuleBox } from './moduleCanvasLayout';
import type { Rect } from '../types/rect';

/** A component of its own: moving and zooming the canvas does not draw it again. */
const props = defineProps<{
  graph: AppGraph;
}>();

const emit = defineEmits<{
  (e: 'toggle', moduleName: string): void;
  (e: 'open-class', classId: string): void;
}>();

const hoveredModule = ref<string | null>(null);
const hoveredClass = ref<string | null>(null);

/** Many lines as one path: thousands of elements would make the page slow. */
function joinPaths(links: AppLink[]): string {
  return links.map((link) => link.d).join(' ');
}

const usesPath = computed(() => joinPaths(props.graph.links.filter((link) => link.kind === 'uses')));
const inheritsPath = computed(() => joinPaths(props.graph.links.filter((link) => link.kind === 'inherits')));

/** The relations of the class under the pointer, or else of the module with other modules. */
const hot = computed(() => {
  const links = props.graph.links;
  const cls = hoveredClass.value;
  if (cls && props.graph.places.has(cls)) {
    return { out: links.filter((link) => link.from === cls), in: links.filter((link) => link.to === cls) };
  }
  const name = hoveredModule.value;
  if (!name) return null;
  const outside = links.filter((link) => link.fromModule !== link.toModule);
  return {
    out: outside.filter((link) => link.fromModule === name),
    in: outside.filter((link) => link.toModule === name),
  };
});

/** The modules that stay visible while something is under the pointer. */
const hotModules = computed(() => {
  if (!hot.value) return null;
  const names = [...hot.value.out, ...hot.value.in].flatMap((link) => [link.fromModule, link.toModule]);
  return new Set([hoveredModule.value, ...names]);
});

/** The places at the other ends of the shown relations. */
function framesOf(ids: string[]): Rect[] {
  return [...new Set(ids)].flatMap((id) => props.graph.places.get(id) ?? []);
}

const usedFrames = computed(() => framesOf(hot.value?.out.map((link) => link.to) ?? []));
const userFrames = computed(() => framesOf(hot.value?.in.map((link) => link.from) ?? []));

/** A module without a relation to what is under the pointer fades. */
function toneOf(box: ModuleBox): 'normal' | 'dim' {
  return !hotModules.value || hotModules.value.has(box.mod.module) ? 'normal' : 'dim';
}

// the pointer is elsewhere when the page comes back from a class
onDeactivated(() => {
  hoveredModule.value = null;
  hoveredClass.value = null;
});
</script>

<template>
  <g>
    <text v-for="label in graph.labels" :key="`${label.x}:${label.y}`" :x="label.x" :y="label.y" class="ra-modcanvas__col-label">
      {{ label.label }}
    </text>
    <path :d="usesPath" class="ra-modcanvas__link" :class="{ 'is-dim': hot }" />
    <path :d="inheritsPath" class="ra-modcanvas__link is-inherits" :class="{ 'is-dim': hot }" />
    <RaModuleNodeBox
      v-for="box in graph.boxes"
      :key="box.mod.module"
      :box="box"
      :tone="toneOf(box)"
      :selected="false"
      @toggle="emit('toggle', $event)"
      @hover="hoveredModule = $event"
      @open-class="emit('open-class', $event)"
      @hover-class="hoveredClass = $event"
    />
    <g v-if="hot" class="ra-appgraph__hot">
      <path :d="joinPaths(hot.out)" class="ra-modcanvas__link is-out" />
      <path :d="joinPaths(hot.in)" class="ra-modcanvas__link is-in" />
      <rect v-for="(frame, i) in usedFrames" :key="`out${i}`" :x="frame.x" :y="frame.y" :width="frame.width" :height="frame.height" rx="6" class="ra-modcanvas__link is-out" />
      <rect v-for="(frame, i) in userFrames" :key="`in${i}`" :x="frame.x" :y="frame.y" :width="frame.width" :height="frame.height" rx="6" class="ra-modcanvas__link is-in" />
    </g>
  </g>
</template>
