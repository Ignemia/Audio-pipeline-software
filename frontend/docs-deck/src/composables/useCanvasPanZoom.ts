import { clampNumber } from '@shared/types/common';
import { computed, onBeforeUnmount, reactive, type Ref } from 'vue';
import type { Rect } from '../types/rect';

const MIN_ZOOM = 0.06;
const MAX_ZOOM = 3;
const WHEEL_SPEED = 0.0015;
const DRAG_THRESHOLD_PX = 4;
/** The room left around a box that the view moves to. */
const FOCUS_PAD_PX = 16;
export const ZOOM_STEP = 1.25;

/** The pointer of a running drag, where it went down and where the view was then. */
interface Drag {
  pointerId: number;
  startX: number;
  startY: number;
  viewX: number;
  viewY: number;
}

/** How far to move a box along one axis so that all of it is in view; one that is too long shows its start. */
function shiftIntoView(start: number, size: number, viewSize: number): number {
  const room = viewSize - size;
  if (start >= 0 && start <= room) return 0;
  const pad = clampNumber(room / 2, 0, FOCUS_PAD_PX);
  return clampNumber(start, pad, Math.max(pad, room - pad)) - start;
}

/** Infinite-canvas pan (drag) and cursor-anchored zoom (wheel) for an SVG viewport. */
export function useCanvasPanZoom(svgRef: Ref<SVGSVGElement | null>) {
  const view = reactive({ x: 0, y: 0, zoom: 1 });
  let drag: Drag | null = null;
  let dragMoved = false;

  const transform = computed(() => `translate(${view.x} ${view.y}) scale(${view.zoom})`);

  /** The size of the drawing area on the screen. */
  function viewportSize(): { width: number; height: number } {
    const rect = svgRef.value?.getBoundingClientRect();
    return { width: rect?.width ?? 1, height: rect?.height ?? 1 };
  }

  /** Zoom so that the point under (pointX, pointY) stays where it is. */
  function zoomAt(pointX: number, pointY: number, nextZoom: number): void {
    const zoom = clampNumber(nextZoom, MIN_ZOOM, MAX_ZOOM);
    view.x = pointX - (pointX - view.x) * (zoom / view.zoom);
    view.y = pointY - (pointY - view.y) * (zoom / view.zoom);
    view.zoom = zoom;
  }

  /** Zoom in or out at the mouse cursor. */
  function onWheel(event: WheelEvent): void {
    const rect = svgRef.value?.getBoundingClientRect();
    if (!rect) return;
    const factor = Math.exp(-event.deltaY * WHEEL_SPEED);
    zoomAt(event.clientX - rect.left, event.clientY - rect.top, view.zoom * factor);
  }

  /** Move the drawing with the dragging pointer. */
  function onPointerMove(event: PointerEvent): void {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const movedX = event.clientX - drag.startX;
    const movedY = event.clientY - drag.startY;
    if (Math.abs(movedX) + Math.abs(movedY) > DRAG_THRESHOLD_PX) dragMoved = true;
    view.x = drag.viewX + movedX;
    view.y = drag.viewY + movedY;
  }

  /** Stop dragging and stop listening to the pointer. */
  function endDrag(): void {
    drag = null;
    window.removeEventListener('pointermove', onPointerMove);
    window.removeEventListener('pointerup', onPointerEnd);
    window.removeEventListener('pointercancel', onPointerEnd);
  }

  /** The dragging pointer was lifted, or the system took it away from the page. */
  function onPointerEnd(event: PointerEvent): void {
    if (event.pointerId === drag?.pointerId) endDrag();
  }

  /** Start a drag with the main button, unless one is running. */
  function onPointerDown(event: PointerEvent): void {
    if (event.button !== 0 || drag) return;
    drag = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      viewX: view.x,
      viewY: view.y,
    };
    dragMoved = false;
    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', onPointerEnd);
    window.addEventListener('pointercancel', onPointerEnd);
  }

  /** True when the pointer gesture that produced the current click was a pan, not a click. */
  function wasDrag(): boolean {
    return dragMoved;
  }

  /** A key press is never the end of a drag. */
  function forgetDrag(): void {
    dragMoved = false;
  }

  /** Scale and centre the view so that the area is in sight. */
  function fitTo(area: Rect, pad = 40, maxZoom = 1.1): void {
    const { width, height } = viewportSize();
    const fitting = Math.min((width - pad * 2) / area.width, (height - pad * 2) / area.height, maxZoom);
    const zoom = clampNumber(fitting, MIN_ZOOM, MAX_ZOOM);
    view.zoom = zoom;
    view.x = (width - area.width * zoom) / 2 - area.x * zoom;
    view.y = (height - area.height * zoom) / 2 - area.y * zoom;
  }

  /** Move the view to the box that the keyboard focus reached, unless it is in view or a drag is running. */
  function revealFocus(event: FocusEvent): void {
    const target = event.target as Element | null;
    const frame = svgRef.value?.getBoundingClientRect();
    // a click focuses a box too, but the pointer is already on it
    if (drag || !frame || !target?.matches(':focus-visible')) return;
    const box = target.getBoundingClientRect();
    view.x += shiftIntoView(box.left - frame.left, box.width, frame.width);
    view.y += shiftIntoView(box.top - frame.top, box.height, frame.height);
  }

  /** Zoom in or out around the middle of the drawing area. */
  function zoomBy(factor: number): void {
    const { width, height } = viewportSize();
    zoomAt(width / 2, height / 2, view.zoom * factor);
  }

  /** Back to the drawing at full size, from its top left corner. */
  function reset(): void {
    Object.assign(view, { x: 0, y: 0, zoom: 1 });
  }

  onBeforeUnmount(endDrag);

  return {
    view, transform, onWheel, onPointerDown, wasDrag, fitTo, revealFocus, zoomBy, reset, forgetDrag,
  };
}
