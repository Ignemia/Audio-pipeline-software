<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { HpfUiConstants } from '../../constants/dspUiConstants';
import { drawHpfCurve } from '../../workstation/hpfCanvas';
import { setNodeConfigMode } from '../../workstation/wsPopup';
import HelpBtn from './HelpBtn.vue';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The value of the input or list an event came from. */
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;
const canvas = ref<HTMLCanvasElement | null>(null);
const SLOPES: readonly { value: string; label: string }[] = [
  { value: '6 dB/oct', label: '6 dB/oct (1st Order Gentle)' },
  { value: '12 dB/oct', label: '12 dB/oct (2nd Order)' },
  { value: '18 dB/oct', label: '18 dB/oct (3rd Order, Default)' },
  { value: '24 dB/oct', label: '24 dB/oct (4th Order Brickwall)' },
];

const NEUTRAL_Q_SNAP = 0.01;

/** The 0.05 slider steps skip 0.707, so the nearest step (0.70) selects it (KD-022). */
function setQ(raw: string): void {
  const q = parseFloat(raw);
  props.nodeState.qFactor = Math.abs(q - HpfUiConstants.NEUTRAL_Q) < NEUTRAL_Q_SNAP ? HpfUiConstants.NEUTRAL_Q : q;
}

/** Take a Basic cutoff over and stay in Basic. */
function pickBasic(cutoff: number): void {
  props.nodeState.cutoff = cutoff;
  setNodeConfigMode('basic');
}

/** Draw the response curve, which only Advanced shows. */
function redraw(): void {
  if (props.adv) drawHpfCurve(canvas.value, Number(props.nodeState.cutoff));
}

onMounted(() => {
  window.setTimeout(redraw, 10);
});
watch(() => props.nodeState.cutoff, redraw);
</script>

<template>
  <div v-if="!adv" class="ra-param-stack">
    <div class="ra-param-card">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Desk Rumble &amp; Plosive Filter</span><HelpBtn help-key="hpf_cutoff" /></span>
        <span id="val-hpf-basic" class="ra-param-val">{{ nodeState.cutoff }} Hz</span>
      </div>
      <div class="ra-seg-options">
        <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.cutoff === 65 }" @click="pickBasic(65)">Gentle (65 Hz)</button>
        <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.cutoff === 85 }" @click="pickBasic(85)">Standard (85 Hz)</button>
        <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.cutoff === 110 }" @click="pickBasic(110)">Heavy Bump Cut (110 Hz)</button>
      </div>
    </div>
  </div>

  <div v-else class="ra-param-stack">
    <div class="ra-hpf-curve"><canvas id="hpf-canvas" ref="canvas"></canvas></div>
    <div class="ra-param-grid">
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Cutoff Frequency</span><HelpBtn help-key="hpf_cutoff" /></span>
          <span id="val-hpf-cut" class="ra-param-val">{{ nodeState.cutoff }} Hz</span>
        </div>
        <input type="range" class="ra-param-slider" :min="HpfUiConstants.MIN_CUTOFF_HZ" :max="HpfUiConstants.MAX_CUTOFF_HZ" step="5" :value="nodeState.cutoff" @input="nodeState.cutoff = parseInt(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Q Resonance Factor</span><HelpBtn help-key="hpf_q" /></span>
          <span id="val-hpf-q" class="ra-param-val">{{ Number(nodeState.qFactor ?? HpfUiConstants.NEUTRAL_Q).toFixed(3) }}</span>
        </div>
        <input type="range" class="ra-param-slider" min="0.5" max="2.0" step="0.05" :value="nodeState.qFactor" @input="setQ(val($event))">
      </div>
      <div class="ra-param-card ra-param-card--wide">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Filter Slope</span><HelpBtn help-key="hpf_slope" /></span>
        </div>
        <select v-select-face class="ra-form-select" @change="nodeState.slope = val($event)">
          <option v-for="o in SLOPES" :key="o.value" :value="o.value" :selected="nodeState.slope === o.value">{{ o.label }}</option>
        </select>
      </div>
    </div>
  </div>
</template>
