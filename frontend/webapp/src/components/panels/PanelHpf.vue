<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { HPF_CUTOFF_CHOICES } from '../../constants/basicChoices';
import { HpfUiConstants, type HpfSlope } from '../../constants/hpfUiConstants';
import { drawHpfCurve } from '../../workstation/hpfCanvas';
import { applyPopupToggle } from '../../workstation/wsPopup';
import HelpBtn from './HelpBtn.vue';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
const canvas = ref<HTMLCanvasElement | null>(null);
const SLOPES: readonly { value: HpfSlope; label: string }[] = [
  { value: HpfUiConstants.SLOPE_ORDER_1, label: '6 dB/oct (1st Order Gentle)' },
  { value: HpfUiConstants.SLOPE_ORDER_2, label: '12 dB/oct (2nd Order)' },
  { value: HpfUiConstants.SLOPE_ORDER_3, label: '18 dB/oct (3rd Order, Default)' },
  { value: HpfUiConstants.SLOPE_ORDER_4, label: '24 dB/oct (4th Order Brickwall)' },
];

const NEUTRAL_Q_SNAP = 0.01;

/** The 0.05 slider steps skip 0.707, so the nearest step (0.70) selects it (KD-022). */
function setQ(raw: string): void {
  const q = parseFloat(raw);
  props.nodeState.qFactor = Math.abs(q - HpfUiConstants.NEUTRAL_Q) < NEUTRAL_Q_SNAP ? HpfUiConstants.NEUTRAL_Q : q;
}

/** Draw the response curve, which only Advanced shows. */
function redraw(): void {
  const { cutoff, slope, qFactor } = props.nodeState;
  drawHpfCurve(canvas.value, Number(cutoff), String(slope), Number(qFactor ?? HpfUiConstants.NEUTRAL_Q));
}

// Reports the first size as well, so it also draws the curve when Advanced opens.
let observer: ResizeObserver | null = null;

/** Follow the size of the curve that is on the page now. */
function observeCurve(): void {
  observer?.disconnect();
  if (canvas.value?.parentElement) observer?.observe(canvas.value.parentElement);
}

onMounted(() => {
  observer = new ResizeObserver(redraw);
  observeCurve();
});
onBeforeUnmount(() => observer?.disconnect());
watch(canvas, observeCurve);
watch(() => [props.nodeState.cutoff, props.nodeState.slope, props.nodeState.qFactor], redraw);
</script>

<template>
  <div v-if="!adv" class="ra-param-stack">
    <div class="ra-param-card">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Desk Rumble &amp; Plosive Filter</span><HelpBtn help-key="hpf_cutoff" /></span>
        <span id="val-hpf-basic" class="ra-param-val">{{ nodeState.cutoff }} Hz</span>
      </div>
      <div class="ra-seg-options" role="group" aria-label="Desk Rumble &amp; Plosive Filter">
        <button v-for="choice in HPF_CUTOFF_CHOICES" :key="choice.value" class="ra-seg-opt-btn"
          :class="{ 'is-active': nodeState.cutoff === choice.value }" :aria-pressed="nodeState.cutoff === choice.value" @click="applyPopupToggle('cutoff', choice.value)">{{ choice.label }}</button>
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
        <input type="range" aria-label="Cutoff Frequency" class="ra-param-slider" :min="HpfUiConstants.MIN_CUTOFF_HZ" :max="HpfUiConstants.MAX_CUTOFF_HZ" step="5" :value="nodeState.cutoff" @input="nodeState.cutoff = parseInt(inputValue($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Q Resonance Factor</span><HelpBtn help-key="hpf_q" /></span>
          <span id="val-hpf-q" class="ra-param-val">{{ Number(nodeState.qFactor ?? HpfUiConstants.NEUTRAL_Q).toFixed(3) }}</span>
        </div>
        <input type="range" aria-label="Q Resonance Factor" class="ra-param-slider" min="0.5" max="2.0" step="0.05" :value="nodeState.qFactor" @input="setQ(inputValue($event))">
      </div>
      <div class="ra-param-card ra-param-card--wide">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Filter Slope</span><HelpBtn help-key="hpf_slope" /></span>
        </div>
        <select v-select-face aria-label="Filter Slope" class="ra-form-select" @change="nodeState.slope = inputValue($event)">
          <option v-for="o in SLOPES" :key="o.value" :value="o.value" :selected="nodeState.slope === o.value">{{ o.label }}</option>
        </select>
      </div>
    </div>
  </div>
</template>
