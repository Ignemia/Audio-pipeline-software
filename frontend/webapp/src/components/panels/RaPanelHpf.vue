<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { HPF_CUTOFF_CHOICES } from '../../constants/basicChoices';
import { HpfUiConstants, type HpfSlope } from '../../constants/hpfUiConstants';
import { drawHpfCurve } from '../../workstation/hpfCanvas';
import { settingsOf } from '../../workstation/nodeSettings';
import { applyPopupToggle } from '../../workstation/wsPopup';
import RaHelpBtn from './RaHelpBtn.vue';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import { inputValue } from '../../workstation/inputEvents';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('hpf', props.nodeState));
const canvas = ref<HTMLCanvasElement | null>(null);
const SLOPE_NOTES: readonly { value: HpfSlope; note: string }[] = [
  { value: HpfUiConstants.SLOPE_ORDER_1, note: '1st Order Gentle' },
  { value: HpfUiConstants.SLOPE_ORDER_2, note: '2nd Order' },
  { value: HpfUiConstants.SLOPE_ORDER_3, note: '3rd Order' },
  { value: HpfUiConstants.SLOPE_ORDER_4, note: '4th Order Brickwall' },
];
/** The slopes in the list; the one a new setup starts with is marked. */
const SLOPES: readonly { value: HpfSlope; label: string }[] = SLOPE_NOTES.map(({ value, note }) => (
  { value, label: `${value} (${note}${value === HpfUiConstants.DEFAULT_SLOPE ? ', Default' : ''})` }));

/** The 0.05 slider steps skip 0.707, so the nearest step (0.70) selects it (KD-022). */
function setQ(qFactor: number): void {
  props.nodeState.qFactor = Math.abs(qFactor - HpfUiConstants.NEUTRAL_Q) < HpfUiConstants.NEUTRAL_Q_SNAP ? HpfUiConstants.NEUTRAL_Q : qFactor;
}

/** Draw the response curve, which only Advanced shows. */
function redraw(): void {
  const { cutoff, slope, qFactor } = settings.value;
  drawHpfCurve(canvas.value, cutoff, slope, qFactor);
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
watch(() => [settings.value.cutoff, settings.value.slope, settings.value.qFactor], redraw);
</script>

<template>
  <div v-if="!adv" class="ra-param-stack">
    <RaParamChoice label="Rumble and Pop Filter" help="hpf_cutoff" text-id="ra-val-hpf-basic" :text="`${settings.cutoff} Hz`"
      :options="HPF_CUTOFF_CHOICES" :value="settings.cutoff" @change="applyPopupToggle('cutoff', $event)" />
  </div>

  <div v-else class="ra-param-stack">
    <div class="ra-hpf-curve"><canvas id="ra-hpf-canvas" ref="canvas" role="img" aria-label="High-pass filter curve. The controls below change it."></canvas></div>
    <div class="ra-param-grid">
      <RaParamSlider :slider="{
        id: 'ra-val-hpf-cut', label: 'Cutoff Frequency', help: 'hpf_cutoff', value: settings.cutoff,
        ...HpfUiConstants.CUTOFF_SLIDER, text: `${settings.cutoff} Hz`
      }" @change="nodeState.cutoff = $event" />
      <RaParamSlider :slider="{
        id: 'ra-val-hpf-q', label: 'Q Resonance Factor', help: 'hpf_q', value: settings.qFactor,
        ...HpfUiConstants.Q_SLIDER, text: settings.qFactor.toFixed(3)
      }" @change="setQ($event)" />
      <div class="ra-param-card ra-param-card--wide">
        <div class="ra-param-card__head">
          <span class="ra-param-card__name"><span>Filter Slope</span><RaHelpBtn help-key="hpf_slope" /></span>
        </div>
        <select v-select-face aria-label="Filter Slope" class="ra-select" @change="nodeState.slope = inputValue($event)">
          <option v-for="option in SLOPES" :key="option.value" :value="option.value" :selected="settings.slope === option.value">{{ option.label }}</option>
        </select>
      </div>
    </div>
  </div>
</template>
