<script setup lang="ts">
// EQ curve + simulated RTA canvas with point dragging (legacy drawEqCurve / onEqCanvasPointer* / processEqDrag).
import { onBeforeUnmount, onMounted, ref } from 'vue';
import type { NodeBaseState } from '../../types/pipeline';
import { drawEqCanvas, stepRtaSimulation, type EqGeometry, type EqPoint } from '../../workstation/eqCanvas';

const props = defineProps<{ s: NodeBaseState; adv: boolean }>();
const canvas = ref<HTMLCanvasElement | null>(null);
let animId: number | null = null;
let dragged = -1;
let hovered = -1;
let points: EqPoint[] = [];
let geometry: EqGeometry | null = null;

const gains = (): number[] => (Array.isArray(props.s.gains) ? (props.s.gains as number[]) : []);
const freqs = (): number[] | undefined => (Array.isArray(props.s.frequencies) ? (props.s.frequencies as number[]) : undefined);

function draw(): void {
  const res = drawEqCanvas(canvas.value, {
    gains: gains(),
    frequencies: freqs(),
    curveType: typeof props.s.curveType === 'string' && props.s.curveType ? props.s.curveType : 'bezier',
    adv: props.adv,
    lockHorizontal: props.s.lockHorizontal,
    lockVertical: props.s.lockVertical,
    hovered,
    dragged,
  });
  if (res) {
    points = res.points;
    geometry = res.geometry;
  }
}

function frame(): void {
  stepRtaSimulation();
  if (Array.isArray(props.s.gains)) draw();
  animId = requestAnimationFrame(frame);
}

function moveFlags(shift: boolean): { h: boolean; v: boolean } {
  return { h: props.adv && props.s.lockHorizontal === false && !shift, v: !props.s.lockVertical };
}

function setCursor(onPoint: boolean, grabbing: boolean, shift: boolean): void {
  const el = canvas.value;
  if (!el) return;
  if (!onPoint) {
    el.style.cursor = 'crosshair';
    return;
  }
  const f = moveFlags(shift);
  if (f.v && f.h) el.style.cursor = grabbing ? 'grabbing' : 'grab';
  else if (f.v) el.style.cursor = 'ns-resize';
  else if (f.h) el.style.cursor = 'ew-resize';
  else el.style.cursor = 'not-allowed';
}

function localXY(e: PointerEvent): { mx: number; my: number } {
  const el = canvas.value as HTMLCanvasElement;
  const rect = el.getBoundingClientRect();
  return { mx: (e.clientX - rect.left) * (el.width / rect.width), my: (e.clientY - rect.top) * (el.height / rect.height) };
}

function nearest(mx: number, my: number): number {
  let best = -1;
  let minDist = 18;
  for (const pt of points) {
    const d = Math.hypot(mx - pt.x, my - pt.y);
    if (d < minDist) {
      minDist = d;
      best = pt.originalIndex;
    }
  }
  return best;
}

function roundDragFreq(rawF: number): number {
  if (rawF < 100) return Math.round(rawF);
  if (rawF < 1000) return Math.round(rawF / 5) * 5;
  if (rawF < 5000) return Math.round(rawF / 20) * 20;
  return Math.round(rawF / 50) * 50;
}

function processDrag(mx: number, my: number, shift: boolean): void {
  const g = gains();
  const f = freqs();
  if (dragged === -1 || !geometry || !Array.isArray(props.s.gains) || !f) return;
  const idx = dragged;
  const n = f.length;
  const flags = moveFlags(shift);
  if (flags.v) {
    const rawGain = ((geometry.zeroY - my) / (geometry.h * 0.38)) * 15;
    g[idx] = Math.max(-15, Math.min(15, Math.round(rawGain * 10) / 10));
  }
  if (flags.h) {
    let fMin = idx > 0 ? Math.round(f[idx - 1] * 1.05 + 1) : 20;
    let fMax = idx < n - 1 ? Math.round(f[idx + 1] * 0.95 - 1) : 20000;
    if (fMin >= fMax) {
      fMin = idx > 0 ? f[idx - 1] + 1 : 20;
      fMax = idx < n - 1 ? f[idx + 1] - 1 : 20000;
      if (fMin >= fMax) fMin = fMax;
    }
    const normX = Math.max(0, Math.min(1, (mx - geometry.startX) / geometry.totalBarsWidth));
    const rawF = Math.pow(10, geometry.minLog + normX * (geometry.maxLog - geometry.minLog));
    f[idx] = Math.max(fMin, Math.min(fMax, roundDragFreq(rawF)));
  }
  draw();
}

function onDown(e: PointerEvent): void {
  if (!canvas.value || points.length === 0) return;
  const { mx, my } = localXY(e);
  const idx = nearest(mx, my);
  if (idx === -1) return;
  dragged = idx;
  hovered = idx;
  try {
    canvas.value.setPointerCapture(e.pointerId);
  } catch {
    // Pointer capture is best-effort (legacy swallowed this too).
  }
  setCursor(true, true, e.shiftKey);
  processDrag(mx, my, e.shiftKey);
  e.preventDefault();
}

function onMove(e: PointerEvent): void {
  if (!canvas.value) return;
  const { mx, my } = localXY(e);
  if (dragged !== -1) {
    setCursor(true, true, e.shiftKey);
    processDrag(mx, my, e.shiftKey);
    e.preventDefault();
    return;
  }
  const h = points.length > 0 ? nearest(mx, my) : -1;
  if (h !== hovered) {
    hovered = h;
    setCursor(h !== -1, false, e.shiftKey);
    draw();
  }
}

function onUp(e: PointerEvent): void {
  const el = canvas.value;
  if (el && el.hasPointerCapture(e.pointerId)) {
    try {
      el.releasePointerCapture(e.pointerId);
    } catch {
      // Release is best-effort.
    }
  }
  dragged = -1;
  setCursor(hovered !== -1, false, false);
  draw();
}

function onLeave(): void {
  if (dragged === -1 && hovered !== -1) {
    hovered = -1;
    draw();
  }
}

onMounted(() => {
  animId = requestAnimationFrame(frame);
});
onBeforeUnmount(() => {
  if (animId) cancelAnimationFrame(animId);
});
</script>

<template>
  <div class="ra-eq-canvas-box">
    <canvas id="eq-canvas" ref="canvas" style="width: 100%; height: 100%; display: block;"
      @pointerdown="onDown" @pointermove="onMove" @pointerup="onUp" @pointercancel="onUp" @mouseleave="onLeave"></canvas>
  </div>
</template>
