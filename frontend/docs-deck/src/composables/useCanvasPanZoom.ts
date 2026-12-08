import { computed, onBeforeUnmount, reactive, type Ref } from 'vue';

export interface CanvasRect {
  x: number;
  y: number;
  w: number;
  h: number;
}

const MIN_ZOOM = 0.06;
const MAX_ZOOM = 3;
const WHEEL_SPEED = 0.0015;
const DRAG_THRESHOLD_PX = 4;

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

/** Infinite-canvas pan (drag) and cursor-anchored zoom (wheel) for an SVG viewport. */
export function useCanvasPanZoom(svgRef: Ref<SVGSVGElement | null>) {
  const view = reactive({ x: 0, y: 0, k: 1 });
  let drag: { sx: number; sy: number; vx: number; vy: number } | null = null;
  let dragMoved = false;

  const transform = computed(() => `translate(${view.x} ${view.y}) scale(${view.k})`);

  function viewportSize(): { w: number; h: number } {
    const rect = svgRef.value?.getBoundingClientRect();
    return { w: rect?.width ?? 1, h: rect?.height ?? 1 };
  }

  function zoomAt(px: number, py: number, nextK: number): void {
    const k = clamp(nextK, MIN_ZOOM, MAX_ZOOM);
    view.x = px - (px - view.x) * (k / view.k);
    view.y = py - (py - view.y) * (k / view.k);
    view.k = k;
  }

  function onWheel(e: WheelEvent): void {
    const rect = svgRef.value?.getBoundingClientRect();
    if (!rect) return;
    zoomAt(e.clientX - rect.left, e.clientY - rect.top, view.k * Math.exp(-e.deltaY * WHEEL_SPEED));
  }

  function onPointerMove(e: PointerEvent): void {
    if (!drag) return;
    const dx = e.clientX - drag.sx;
    const dy = e.clientY - drag.sy;
    if (Math.abs(dx) + Math.abs(dy) > DRAG_THRESHOLD_PX) dragMoved = true;
    view.x = drag.vx + dx;
    view.y = drag.vy + dy;
  }

  function onPointerUp(): void {
    drag = null;
    window.removeEventListener('pointermove', onPointerMove);
    window.removeEventListener('pointerup', onPointerUp);
  }

  function onPointerDown(e: PointerEvent): void {
    if (e.button !== 0) return;
    drag = { sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y };
    dragMoved = false;
    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', onPointerUp);
  }

  /** True when the pointer gesture that produced the current click was a pan, not a click. */
  function wasDrag(): boolean {
    return dragMoved;
  }

  function fitTo(r: CanvasRect, pad = 40, maxK = 1.1): void {
    const { w, h } = viewportSize();
    const k = clamp(Math.min((w - pad * 2) / r.w, (h - pad * 2) / r.h, maxK), MIN_ZOOM, MAX_ZOOM);
    view.k = k;
    view.x = (w - r.w * k) / 2 - r.x * k;
    view.y = (h - r.h * k) / 2 - r.y * k;
  }

  function zoomBy(factor: number): void {
    const { w, h } = viewportSize();
    zoomAt(w / 2, h / 2, view.k * factor);
  }

  onBeforeUnmount(onPointerUp);

  return { view, transform, onWheel, onPointerDown, wasDrag, fitTo, zoomBy };
}
