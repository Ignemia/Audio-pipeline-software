<script setup lang="ts">
// Equalizer plot with point and tangent-handle dragging. The lines are the backend's. The live
// spectrum is drawn on its own canvas behind, outside Vue's reactivity (M-15).
import { computed, onBeforeUnmount, onMounted, ref, watch, watchEffect } from 'vue';
import { EqCurveTypes } from '../../constants/eqCurveTypes';
import type { EqSettings } from '../../types/nodeSettings';
import type { NodeBaseState } from '../../types/pipeline';
import { connection } from '../../workstation/connection';
import { drawEqCanvas, type EqHandle, type EqPoint } from '../../workstation/eqCanvas';
import { snapGain } from '../../workstation/eqGeometry';
import { clampBandFrequency } from '../../workstation/eqMath';
import { plotNotice } from '../../workstation/eqPlotNotice';
import { HANDLE_MIN_HZ_RATIO, nearestItem, PLOT_MARGIN, plotCursor, ratioToHz, slopeFromPointer, withSlope, yToDb } from '../../workstation/eqView';
import { settingsOf } from '../../workstation/nodeSettings';
import { spectrumStatus, spectrumStream } from '../../workstation/spectrumFeed';
import { outputGainInSpectrum, paintSpectrumLayer } from '../../workstation/spectrumLayer';
import { spectrumPrefs } from '../../workstation/spectrumPrefs';
import type { SpectrumFrame } from '../../workstation/spectrumStream';
import { eqResponse, eqResponseFailed } from '../../workstation/eqResponseStore';
import { flushNodePreview, scheduleNodePreview } from '../../workstation/nodeParamQueue';

const props = defineProps<{ nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('eq', props.nodeState));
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
    paintSpectrumLayer(spectrumCanvas.value, spectrum, spectrumPrefs.viewAb, outputGainInSpectrum(props.nodeState));
  });
}

watch([() => spectrumPrefs.viewAb, () => outputGainInSpectrum(props.nodeState)], requestSpectrumDraw);

const notice = computed(() => plotNotice({
  online: connection.online,
  curveFailed: eqResponseFailed.value,
  showSpectrum: spectrumPrefs.showSpectrum,
  spectrumFailed: spectrumStatus.failed,
  spectrumQuiet: spectrumStatus.quiet,
  spectrumNoAudio: spectrumStatus.noAudio,
}));

/** One of the per-band lists of the settings, empty when missing. */
const list = (key: keyof Pick<EqSettings, 'gains' | 'frequencies' | 'slopes' | 'slopeManual'>): number[] => (Array.isArray(props.nodeState[key]) ? (props.nodeState[key] as number[]) : []);

watchEffect(() => {
  void resized.value;
  const res = drawEqCanvas(canvas.value, {
    gains: [...list('gains')],
    frequencies: [...list('frequencies')],
    slopes: [...list('slopes')],
    slopeManual: [...list('slopeManual')],
    response: eqResponse.value,
    showHandles: props.adv && settings.value.curveType === EqCurveTypes.HANDLES,
    hovered: hovered.value,
    dragged: dragged.value,
  });
  points = res ? res.points : [];
  handles = res ? res.handles : [];
}, { flush: 'post' });

/** Pointer position in the CSS pixels the plot is drawn in, with its size; null when unmounted or zero-sized. */
function localXY(ev: PointerEvent): { x: number; y: number; width: number; height: number } | null {
  const plot = canvas.value;
  if (!plot) return null;
  const rect = plot.getBoundingClientRect();
  const { clientWidth: width, clientHeight: height } = plot; // plot.width counts screen pixels
  if (rect.width <= 0 || rect.height <= 0 || width <= 2 * PLOT_MARGIN || height <= 0) return null;
  const x = (ev.clientX - rect.left) * (width / rect.width);
  const y = (ev.clientY - rect.top) * (height / rect.height);
  return { x, y, width, height };
}

/** The point or handle under the pointer, whichever is closer. */
function itemAt(x: number, y: number): EqPoint | EqHandle | null {
  return nearestItem<EqPoint | EqHandle>([...points, ...handles], x, y);
}

/** What a drag of a point may change now; Shift keeps the frequency. */
function freedom(ev: PointerEvent): { gain: boolean; frequency: boolean } {
  return { gain: !settings.value.lockVertical, frequency: props.adv && !settings.value.lockHorizontal && !ev.shiftKey };
}

/** Mouse pointer for what lies under it. */
function setCursor(ev: PointerEvent, item: EqPoint | EqHandle | null, grabbing: boolean): void {
  if (!canvas.value) return;
  const free = item && 'side' in item ? { gain: true, frequency: true } : freedom(ev);
  canvas.value.style.cursor = item ? plotCursor(free, grabbing) : 'crosshair';
}

/** Set the slope of a point so that its handle follows the pointer. */
function moveHandle(at: NonNullable<ReturnType<typeof localXY>>, hz: number, grabbed: EqHandle): void {
  const band = grabbed.index;
  const frequencies = list('frequencies');
  const gains = list('gains');
  if (band < 0 || band >= frequencies.length || band >= gains.length || !Number.isFinite(hz) || hz <= 0) return;
  const beside = grabbed.side < 0
    ? Math.min(hz, frequencies[band] / HANDLE_MIN_HZ_RATIO)
    : Math.max(hz, frequencies[band] * HANDLE_MIN_HZ_RATIO);
  const slope = slopeFromPointer(frequencies[band], gains[band], beside, yToDb(at.y, at.height));
  if (!Number.isFinite(slope)) return;
  Object.assign(props.nodeState, withSlope(frequencies.length, list('slopes'), list('slopeManual'), band, slope));
}

/** Move the grabbed point or handle and let the change be heard. */
function drag(ev: PointerEvent): void {
  const at = localXY(ev);
  if (!at) return;
  const hz = ratioToHz((at.x - PLOT_MARGIN) / (at.width - 2 * PLOT_MARGIN));
  if (!Number.isFinite(hz) || hz <= 0) return;
  if (handle) moveHandle(at, hz, handle);
  else {
    const band = dragged.value;
    const free = freedom(ev);
    const gains = list('gains');
    const frequencies = list('frequencies');
    if (free.gain && band >= 0 && band < gains.length) {
      const nextGain = snapGain(yToDb(at.y, at.height));
      if (Number.isFinite(nextGain)) gains[band] = nextGain;
    }
    if (free.frequency && band >= 0 && band < frequencies.length) {
      frequencies[band] = clampBandFrequency(frequencies, band, Math.round(hz));
    }
  }
  setCursor(ev, handle ?? points[dragged.value] ?? null, true);
  scheduleNodePreview('eq', props.nodeState);
}

/** Grab the point or handle under the pointer. */
function onDown(ev: PointerEvent): void {
  if (ev.button !== 0) return;
  const at = localXY(ev);
  if (!at) return;
  const hit = itemAt(at.x, at.y);
  if (!hit) return;
  handle = 'side' in hit ? hit : null;
  dragged.value = hit.index;
  canvas.value?.setPointerCapture(ev.pointerId);
  setCursor(ev, hit, true);
  ev.preventDefault();
}

/** Drag what is grabbed, else highlight what could be. */
function onMove(ev: PointerEvent): void {
  if (dragged.value !== -1) {
    drag(ev);
    return;
  }
  const at = localXY(ev);
  if (!at) return;
  const hit = itemAt(at.x, at.y);
  hovered.value = hit ? hit.index : -1;
  setCursor(ev, hit, false);
}

/** Let go and send the final position at once (EQ-U3). */
function onUp(ev: PointerEvent): void {
  if (dragged.value === -1) return;
  dragged.value = -1;
  handle = null;
  const at = localXY(ev);
  setCursor(ev, at ? itemAt(at.x, at.y) : null, false);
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
  <div class="ra-plot">
    <canvas ref="spectrumCanvas" class="ra-plot__spectrum" aria-hidden="true"></canvas>
    <canvas id="ra-eq-canvas" ref="canvas" class="ra-plot__curve"
      role="img" aria-label="Equalizer curve. The gain sliders below change it with the keyboard."
      @pointerdown="onDown" @pointermove="onMove" @pointerup="onUp" @pointercancel="onUp" @mouseleave="hovered = -1"></canvas>
    <span v-if="notice" class="ra-plot__notice">{{ notice }}</span>
  </div>
</template>
