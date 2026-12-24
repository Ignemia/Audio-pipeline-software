<script setup lang="ts">
// Equalizer plot with point and tangent-handle dragging. The lines are the backend's. The live
// spectrum is drawn on its own canvas behind, outside Vue's reactivity (M-15).
import { computed, onBeforeUnmount, onMounted, ref, watch, watchEffect } from 'vue';
import { EqCurveTypes } from '../../constants/eqCurveTypes';
import type { NodeBaseState } from '../../types/pipeline';
import { drawEqCanvas, type EqHandle, type EqPoint } from '../../workstation/eqCanvas';
import { snapGain } from '../../workstation/eqGeometry';
import { clampBandFrequency } from '../../workstation/eqMath';
import { plotNotice } from '../../workstation/eqPlotNotice';
import { HANDLE_MIN_HZ_RATIO, nearestItem, PLOT_MARGIN, plotCursor, ratioToHz, slopeFromPointer, withSlope, yToDb } from '../../workstation/eqView';
import { spectrumStatus, spectrumStream } from '../../workstation/spectrumFeed';
import { outputGainInSpectrum, paintSpectrumLayer } from '../../workstation/spectrumLayer';
import { spectrumPrefs } from '../../workstation/spectrumPrefs';
import type { SpectrumFrame } from '../../workstation/spectrumStream';
import { bridge } from '../../workstation/wsState';
import { eqResponse, eqResponseFailed, flushNodePreview, scheduleNodePreview } from '../../workstation/wsSync';

const props = defineProps<{ s: NodeBaseState; adv: boolean }>();
const canvas = ref<HTMLCanvasElement | null>(null);
const dragged = ref(-1);
const hovered = ref(-1);
const resized = ref(0);
let handle: EqHandle | null = null;
let points: EqPoint[] = [];
let handles: EqHandle[] = [];
let observer: ResizeObserver | null = null;
const spectrumCanvas = ref<HTMLCanvasElement | null>(null);
let spectrum: SpectrumFrame | null = null; // not reactive: a new frame must not redraw the equalizer
let spectrumDraw: number | null = null;
let leaveSpectrum: (() => void) | null = null;

/** At most one spectrum picture per animation frame. */
function requestSpectrumDraw(): void {
  if (spectrumDraw !== null) return;
  spectrumDraw = window.requestAnimationFrame(() => {
    spectrumDraw = null;
    const ratio = window.devicePixelRatio || 1;
    paintSpectrumLayer(spectrumCanvas.value, spectrum, spectrumPrefs.viewAb, ratio, outputGainInSpectrum(props.s));
  });
}

watch([() => spectrumPrefs.viewAb, () => outputGainInSpectrum(props.s)], requestSpectrumDraw);

const notice = computed(() => plotNotice({
  online: bridge.online,
  curveFailed: eqResponseFailed.value,
  showSpectrum: spectrumPrefs.showSpectrum,
  spectrumFailed: spectrumStatus.failed,
  spectrumQuiet: spectrumStatus.quiet,
  spectrumNoAudio: spectrumStatus.noAudio,
}));

/** One of the per-band lists of the settings, empty when missing. */
const list = (key: string): number[] => (Array.isArray(props.s[key]) ? (props.s[key] as number[]) : []);

watchEffect(() => {
  void resized.value;
  const res = drawEqCanvas(canvas.value, {
    gains: [...list('gains')],
    frequencies: [...list('frequencies')],
    slopes: [...list('slopes')],
    slopeManual: [...list('slopeManual')],
    response: eqResponse.value,
    showHandles: props.adv && props.s.curveType === EqCurveTypes.HANDLES,
    hovered: hovered.value,
    dragged: dragged.value,
  });
  points = res ? res.points : [];
  handles = res ? res.handles : [];
}, { flush: 'post' });

/** Pointer position in canvas pixels, with the canvas size. */
function localXY(e: PointerEvent): { x: number; y: number; w: number; h: number } {
  const el = canvas.value as HTMLCanvasElement;
  const rect = el.getBoundingClientRect();
  const x = (e.clientX - rect.left) * (el.width / rect.width);
  const y = (e.clientY - rect.top) * (el.height / rect.height);
  return { x, y, w: el.width, h: el.height };
}

/** The point or handle under the pointer, whichever is closer. */
function itemAt(x: number, y: number): EqPoint | EqHandle | null {
  return nearestItem<EqPoint | EqHandle>([...points, ...handles], x, y);
}

/** What a drag of a point may change now; Shift keeps the frequency. */
function freedom(e: PointerEvent): { gain: boolean; frequency: boolean } {
  return { gain: !props.s.lockVertical, frequency: props.adv && props.s.lockHorizontal === false && !e.shiftKey };
}

/** Mouse pointer for what lies under it. */
function setCursor(e: PointerEvent, item: EqPoint | EqHandle | null, grabbing: boolean): void {
  if (!canvas.value) return;
  const free = item && 'side' in item ? { gain: true, frequency: true } : freedom(e);
  canvas.value.style.cursor = item ? plotCursor(free, grabbing) : 'crosshair';
}

/** Set the slope of a point so that its handle follows the pointer. */
function moveHandle(at: ReturnType<typeof localXY>, hz: number, grabbed: EqHandle): void {
  const i = grabbed.index;
  const frequencies = list('frequencies');
  const beside = grabbed.side < 0
    ? Math.min(hz, frequencies[i] / HANDLE_MIN_HZ_RATIO)
    : Math.max(hz, frequencies[i] * HANDLE_MIN_HZ_RATIO);
  const slope = slopeFromPointer(frequencies[i], list('gains')[i], beside, yToDb(at.y, at.h));
  Object.assign(props.s, withSlope(frequencies.length, list('slopes'), list('slopeManual'), i, slope));
}

/** Move the grabbed point or handle and let the change be heard. */
function drag(e: PointerEvent): void {
  const at = localXY(e);
  const hz = ratioToHz((at.x - PLOT_MARGIN) / (at.w - 2 * PLOT_MARGIN));
  if (handle) moveHandle(at, hz, handle);
  else {
    const i = dragged.value;
    const free = freedom(e);
    if (free.gain) list('gains')[i] = snapGain(yToDb(at.y, at.h));
    if (free.frequency) list('frequencies')[i] = clampBandFrequency(list('frequencies'), i, Math.round(hz));
  }
  setCursor(e, handle ?? points[dragged.value] ?? null, true);
  scheduleNodePreview('eq', props.s);
}

/** Grab the point or handle under the pointer. */
function onDown(e: PointerEvent): void {
  const { x, y } = localXY(e);
  const hit = itemAt(x, y);
  if (!hit) return;
  handle = 'side' in hit ? hit : null;
  dragged.value = hit.index;
  canvas.value?.setPointerCapture(e.pointerId);
  drag(e);
  e.preventDefault();
}

/** Drag what is grabbed, else highlight what could be. */
function onMove(e: PointerEvent): void {
  if (dragged.value !== -1) {
    drag(e);
    return;
  }
  const { x, y } = localXY(e);
  const hit = itemAt(x, y);
  hovered.value = hit ? hit.index : -1;
  setCursor(e, hit, false);
}

/** Let go and send the final position at once (EQ-U3). */
function onUp(e: PointerEvent): void {
  if (dragged.value === -1) return;
  dragged.value = -1;
  handle = null;
  const { x, y } = localXY(e);
  setCursor(e, itemAt(x, y), false);
  flushNodePreview();
}

onMounted(() => {
  observer = new ResizeObserver(() => {
    resized.value++;
    requestSpectrumDraw();
  });
  if (canvas.value?.parentElement) observer.observe(canvas.value.parentElement);
  leaveSpectrum = spectrumStream.subscribe((frame) => {
    spectrum = frame;
    requestSpectrumDraw();
  });
});
onBeforeUnmount(() => {
  observer?.disconnect();
  leaveSpectrum?.();
  if (spectrumDraw !== null) window.cancelAnimationFrame(spectrumDraw);
});
</script>

<template>
  <div class="ra-eq-canvas-box">
    <canvas ref="spectrumCanvas" class="ra-eq-spectrum" aria-hidden="true"></canvas>
    <canvas id="eq-canvas" ref="canvas" style="width: 100%; height: 100%; display: block;"
      role="img" aria-label="Equalizer curve. The gain sliders below change it with the keyboard."
      @pointerdown="onDown" @pointermove="onMove" @pointerup="onUp" @pointercancel="onUp" @mouseleave="hovered = -1"></canvas>
    <span v-if="notice" class="ra-eq-plot-notice">{{ notice }}</span>
  </div>
</template>
