<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue';
import { useCanvasPanZoom, ZOOM_STEP } from '../composables/useCanvasPanZoom';
import type { Rect } from '../types/rect';

const props = defineProps<{
  /** The area of the drawing that "Fit" brings into view. */
  content: Rect;
  /** What the drawing shows, for screen readers. */
  label: string;
  svgClass?: string;
  height?: number;
  /** In a page that scrolls, the plain wheel scrolls the page and Ctrl + wheel zooms. */
  wheelNeedsCtrl?: boolean;
  /** Start with the whole drawing in view instead of at full size. */
  startFitted?: boolean;
  /** The view starts over when this changes. */
  resetKey?: string | number;
}>();

const svgRef = ref<SVGSVGElement | null>(null);
const {
  transform, onWheel, onPointerDown, wasDrag, fitTo, revealFocus, zoomBy, reset, forgetDrag,
} = useCanvasPanZoom(svgRef);

/** Bring the whole drawing into view. */
function fit(): void {
  fitTo(props.content);
}

/** The first view of a drawing. */
function start(): void {
  if (props.startFitted) fit();
  else reset();
}

/** Zoom on the wheel, unless the wheel is left to the page. */
function zoomOnWheel(event: WheelEvent): void {
  if (props.wheelNeedsCtrl && !event.ctrlKey) return;
  event.preventDefault();
  onWheel(event);
}

onMounted(start);
watch(
  () => props.resetKey,
  () => void nextTick(start)
);

defineExpose({ fitTo, wasDrag });
</script>

<template>
  <div class="ra-panzoom">
    <svg
      ref="svgRef"
      class="ra-panzoom__svg"
      :class="svgClass"
      :height="height"
      role="group"
      :aria-label="label"
      @keydown.capture="forgetDrag"
      @focusin="revealFocus"
      @wheel="zoomOnWheel"
      @pointerdown="onPointerDown"
    >
      <slot name="defs" />
      <g :transform="transform">
        <slot :was-drag="wasDrag" />
      </g>
    </svg>
    <div class="ra-panzoom__buttons">
      <span v-if="wheelNeedsCtrl" class="ra-panzoom__hint">drag to move · Ctrl + wheel zooms</span>
      <button type="button" class="ra-btn ra-btn--sm" aria-label="Zoom in" @click="zoomBy(ZOOM_STEP)">+</button>
      <button type="button" class="ra-btn ra-btn--sm" aria-label="Zoom out" @click="zoomBy(1 / ZOOM_STEP)">−</button>
      <button type="button" class="ra-btn ra-btn--sm" aria-label="Show the whole drawing" @click="fit">Fit</button>
    </div>
  </div>
</template>
