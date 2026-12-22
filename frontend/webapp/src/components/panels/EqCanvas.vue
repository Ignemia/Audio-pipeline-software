<script setup lang="ts">
// Equalizer plot with point and tangent-handle dragging. The lines are the backend's.
import { onBeforeUnmount, onMounted, ref, watchEffect } from 'vue';
import type { NodeBaseState } from '../../types/pipeline';
import { drawEqCanvas, PLOT_MARGIN, type EqHandle, type EqPoint } from '../../workstation/eqCanvas';
import { snapGain } from '../../workstation/eqGeometry';
import { clampBandFrequency } from '../../workstation/eqMath';
import { ratioToHz, slopeFromPointer, withSlope, yToDb } from '../../workstation/eqView';
import { eqResponse, flushNodePreview, scheduleNodePreview } from '../../workstation/wsSync';

const props = defineProps<{ s: NodeBaseState; adv: boolean }>();
const canvas = ref<HTMLCanvasElement | null>(null);
const dragged = ref(-1);
const hovered = ref(-1);
const resized = ref(0);
let handle: EqHandle | null = null;
let points: EqPoint[] = [];
let handles: EqHandle[] = [];
let observer: ResizeObserver | null = null;

const list = (key: string): number[] => (Array.isArray(props.s[key]) ? (props.s[key] as number[]) : []);

watchEffect(() => {
  void resized.value;
  const res = drawEqCanvas(canvas.value, {
    gains: [...list('gains')],
    frequencies: [...list('frequencies')],
    slopes: [...list('slopes')],
    slopeManual: [...list('slopeManual')],
    response: eqResponse.value,
    showHandles: props.adv && props.s.curveType === 'handles',
    hovered: hovered.value,
    dragged: dragged.value,
  });
  points = res ? res.points : [];
  handles = res ? res.handles : [];
}, { flush: 'post' });

function localXY(e: PointerEvent): { x: number; y: number; w: number; h: number } {
  const el = canvas.value as HTMLCanvasElement;
  const rect = el.getBoundingClientRect();
  const x = (e.clientX - rect.left) * (el.width / rect.width);
  const y = (e.clientY - rect.top) * (el.height / rect.height);
  return { x, y, w: el.width, h: el.height };
}

function nearest<T extends EqPoint>(items: T[], x: number, y: number): T | null {
  let best: T | null = null;
  let distance = 14;
  for (const item of items) {
    const d = Math.hypot(x - item.x, y - item.y);
    if (d < distance) {
      distance = d;
      best = item;
    }
  }
  return best;
}

function moveHandle(at: ReturnType<typeof localXY>, hz: number, grabbed: EqHandle): void {
  const i = grabbed.index;
  const f = list('frequencies');
  const beside = grabbed.side < 0 ? Math.min(hz, f[i] * 0.97) : Math.max(hz, f[i] * 1.03);
  const slope = slopeFromPointer(f[i], list('gains')[i], beside, yToDb(at.y, at.h));
  Object.assign(props.s, withSlope(f.length, list('slopes'), list('slopeManual'), i, slope));
}

function drag(e: PointerEvent): void {
  const at = localXY(e);
  const hz = ratioToHz((at.x - PLOT_MARGIN) / (at.w - 2 * PLOT_MARGIN));
  if (handle) moveHandle(at, hz, handle);
  else {
    const i = dragged.value;
    if (!props.s.lockVertical) list('gains')[i] = snapGain(yToDb(at.y, at.h));
    const freeFreq = props.adv && props.s.lockHorizontal === false && !e.shiftKey;
    if (freeFreq) list('frequencies')[i] = clampBandFrequency(list('frequencies'), i, Math.round(hz));
  }
  scheduleNodePreview('eq', props.s);
}

function onDown(e: PointerEvent): void {
  const { x, y } = localXY(e);
  handle = nearest(handles, x, y);
  const hit = handle ?? nearest(points, x, y);
  if (!hit) return;
  dragged.value = hit.index;
  canvas.value?.setPointerCapture(e.pointerId);
  drag(e);
  e.preventDefault();
}

function onMove(e: PointerEvent): void {
  if (dragged.value !== -1) {
    drag(e);
    return;
  }
  const { x, y } = localXY(e);
  const hit = nearest(handles, x, y) ?? nearest(points, x, y);
  hovered.value = hit ? hit.index : -1;
  if (canvas.value) canvas.value.style.cursor = hit ? 'grab' : 'crosshair';
}

function onUp(): void {
  if (dragged.value === -1) return;
  dragged.value = -1;
  handle = null;
  flushNodePreview();
}

onMounted(() => {
  observer = new ResizeObserver(() => resized.value++);
  if (canvas.value?.parentElement) observer.observe(canvas.value.parentElement);
});
onBeforeUnmount(() => observer?.disconnect());
</script>

<template>
  <div class="ra-eq-canvas-box">
    <canvas id="eq-canvas" ref="canvas" style="width: 100%; height: 100%; display: block;"
      @pointerdown="onDown" @pointermove="onMove" @pointerup="onUp" @pointercancel="onUp" @mouseleave="hovered = -1"></canvas>
  </div>
</template>
