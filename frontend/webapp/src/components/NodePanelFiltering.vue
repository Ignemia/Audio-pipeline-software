<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { RaHelpButton, formatHz } from '@shared/index';
import { drawEqResponseAndRta, drawHpfCurve, generateLogFrequencies, TOTAL_RTA_BARS } from '../canvas/rtaSpectrum';
import { PARAM_CLARIFICATIONS } from '../constants/clarifications';
import type { ConfigMode, HardwareTier, NodeBaseState, NodeId } from '../types/pipeline';

const props = defineProps<{
  nodeId: NodeId;
  state: NodeBaseState;
  mode: ConfigMode;
  hardwareTier: HardwareTier;
  telemetry?: Record<string, unknown>;
}>();

const emit = defineEmits<{ (e: 'param-change'): void }>();

const hpfCanvasRef = ref<HTMLCanvasElement | null>(null);
const eqCanvasRef = ref<HTMLCanvasElement | null>(null);
const rtaEnergy = new Array<number>(TOTAL_RTA_BARS).fill(0.08);
const draggingBand = ref<number | null>(null);
const hoveredBand = ref<number | null>(null);
let eqPoints: Array<{ x: number; y: number; freq: number; gain: number }> = [];
let rafId = 0;

function renderHpf(): void {
  if (props.nodeId === 'hpf') drawHpfCurve(hpfCanvasRef.value, Number(props.state.cutoff ?? 85));
}

function stepRtaAndDraw(): void {
  if (props.nodeId !== 'eq') return;
  const spec = props.telemetry?.rta_bands as number[] | undefined;
  for (let i = 0; i < TOTAL_RTA_BARS; i++) {
    const target = spec && spec.length > 0 ? Number(spec[i % spec.length] ?? 0.12) : 0.08 + Math.abs(Math.sin(performance.now() * 0.002 + i * 0.28)) * 0.18;
    rtaEnergy[i] = rtaEnergy[i] * 0.72 + target * 0.28;
  }
  eqPoints = drawEqResponseAndRta(
    eqCanvasRef.value,
    (props.state.frequencies as number[]) ?? [],
    (props.state.gains as number[]) ?? [],
    String(props.state.curveType ?? 'bezier'),
    rtaEnergy,
    hoveredBand.value
  );
  rafId = requestAnimationFrame(stepRtaAndDraw);
}

function onEqPointerDown(ev: PointerEvent): void {
  const canvas = eqCanvasRef.value;
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const x = ev.clientX - rect.left;
  const y = ev.clientY - rect.top;
  let bestIdx: number | null = null;
  let bestDist = 18;
  eqPoints.forEach((p, idx) => {
    const d = Math.hypot(p.x - x, p.y - y);
    if (d < bestDist) {
      bestDist = d;
      bestIdx = idx;
    }
  });
  draggingBand.value = bestIdx;
}

function onEqPointerMove(ev: PointerEvent): void {
  const canvas = eqCanvasRef.value;
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const x = ev.clientX - rect.left;
  const y = ev.clientY - rect.top;
  if (draggingBand.value === null) {
    let hot: number | null = null;
    eqPoints.forEach((p, idx) => { if (Math.hypot(p.x - x, p.y - y) < 14) hot = idx; });
    hoveredBand.value = hot;
    return;
  }
  const gains = [...((props.state.gains as number[]) ?? [])];
  const rawGain = ((rect.height * 0.5 - y) / (rect.height * 0.42)) * 18;
  gains[draggingBand.value] = Math.max(-18, Math.min(18, Math.round(rawGain * 2) / 2));
  props.state.gains = gains;
  emit('param-change');
}

function changeEqBandCount(nextCount: number): void {
  props.state.bandCount = nextCount;
  props.state.frequencies = generateLogFrequencies(nextCount);
  props.state.gains = new Array(nextCount).fill(0);
  emit('param-change');
}

onMounted(() => {
  renderHpf();
  if (props.nodeId === 'eq') rafId = requestAnimationFrame(stepRtaAndDraw);
});

onBeforeUnmount(() => {
  if (rafId) cancelAnimationFrame(rafId);
});

watch(() => [props.nodeId, props.state.cutoff], renderHpf);
</script>

<template>
  <div v-if="nodeId === 'hpf'" class="ra-ctrl-stack">
    <div class="ra-ctrl-card">
      <canvas ref="hpfCanvasRef" width="460" height="120" />
      <div class="ra-ctrl-row"><span>Cutoff <RaHelpButton :item="PARAM_CLARIFICATIONS.hpfCutoff" /></span><span class="ra-mono">{{ state.cutoff }} Hz</span></div>
      <input type="range" class="ra-ctrl-slider" min="20" max="300" step="5" :value="Number(state.cutoff ?? 85)" @input="state.cutoff = parseInt(($event.target as HTMLInputElement).value, 10); emit('param-change')" />
      <div class="ra-preset-bar">
        <button type="button" class="ra-btn ra-btn--sm" @click="state.cutoff = 65; emit('param-change')">65 Hz Warm</button>
        <button type="button" class="ra-btn ra-btn--sm" @click="state.cutoff = 85; emit('param-change')">85 Hz Vocal</button>
        <button type="button" class="ra-btn ra-btn--sm" @click="state.cutoff = 110; emit('param-change')">110 Hz Tight</button>
      </div>
      <div v-if="mode === 'adv'" class="ra-ctrl-row">
        <span>Filter Slope</span>
        <select class="ra-field-input" :value="String(state.slope ?? '18 dB/oct')" @change="state.slope = ($event.target as HTMLSelectElement).value; emit('param-change')">
          <option>12 dB/oct</option><option>18 dB/oct</option><option>24 dB/oct</option>
        </select>
      </div>
    </div>
  </div>

  <div v-else-if="nodeId === 'eq'" class="ra-ctrl-stack">
    <div class="ra-preset-bar">
      <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': state.bandCount === 5 }" @click="changeEqBandCount(5)">5 Band</button>
      <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': state.bandCount === 10 }" @click="changeEqBandCount(10)">10 Band</button>
      <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': state.curveType === 'bezier' }" @click="state.curveType = 'bezier'; emit('param-change')">Bezier</button>
      <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': state.curveType === 'linear' }" @click="state.curveType = 'linear'; emit('param-change')">Linear</button>
      <button type="button" class="ra-btn ra-btn--sm" @click="state.frequencies = generateLogFrequencies(Number(state.bandCount ?? 10)); emit('param-change')">Reset Freqs</button>
    </div>
    <canvas
      id="eq-canvas"
      ref="eqCanvasRef"
      class="ra-eq-canvas"
      @pointerdown="onEqPointerDown"
      @pointermove="onEqPointerMove"
      @pointerup="draggingBand = null"
    />
    <div class="ra-eq-faders">
      <div v-for="(freq, idx) in (state.frequencies as number[])" :key="idx" class="ra-eq-band">
        <span class="ra-mono">{{ ((state.gains as number[])[idx] ?? 0).toFixed(1) }}</span>
        <input
          type="range"
          min="-18"
          max="18"
          step="0.5"
          :value="(state.gains as number[])[idx] ?? 0"
          @input="(state.gains as number[])[idx] = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')"
        />
        <span>{{ formatHz(freq) }}</span>
      </div>
    </div>
  </div>

  <div v-else-if="nodeId === 'denoise'" class="ra-ctrl-stack">
    <div class="ra-ctrl-card">
      <div class="ra-ctrl-row">
        <span>AI Model (Hardware: {{ hardwareTier.toUpperCase() }})</span>
        <select class="ra-field-input" :value="String(state.model ?? 'RNNoise')" @change="state.model = ($event.target as HTMLSelectElement).value; emit('param-change')">
          <option value="RNNoise">RNNoise (Low CPU · Real-Time)</option>
          <option value="DeepFilterNet" :disabled="hardwareTier === 'budget'">DeepFilterNet (Heavy Studio)</option>
        </select>
      </div>
      <div class="ra-ctrl-row"><span>Suppression Cap <RaHelpButton :item="PARAM_CLARIFICATIONS.denoiseLimit" /></span><span class="ra-mono">{{ state.limit }} dB</span></div>
      <input type="range" class="ra-ctrl-slider" min="0" max="60" step="1" :value="Number(state.limit ?? 28)" @input="state.limit = parseInt(($event.target as HTMLInputElement).value, 10); emit('param-change')" />
      <template v-if="mode === 'adv'">
        <div class="ra-ctrl-row"><span>VAD Gate Threshold</span><span class="ra-mono">{{ Number(state.vadThresh ?? 0.5).toFixed(2) }}</span></div>
        <input type="range" class="ra-ctrl-slider" min="0.05" max="0.95" step="0.05" :value="Number(state.vadThresh ?? 0.5)" @input="state.vadThresh = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      </template>
    </div>
  </div>
</template>
