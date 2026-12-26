<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { drawHpfCurve } from '../../workstation/hpfCanvas';
import { setNodeConfigMode } from '../../workstation/wsPopup';
import HelpBtn from './HelpBtn.vue';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;
const canvas = ref<HTMLCanvasElement | null>(null);
const SLOPES: Array<[string, string]> = [
  ['6 dB/oct', '6 dB/oct (1st Order Gentle)'],
  ['12 dB/oct', '12 dB/oct (2nd Order)'],
  ['18 dB/oct', '18 dB/oct (3rd Order, Default)'],
  ['24 dB/oct', '24 dB/oct (4th Order Brickwall)'],
];

const NEUTRAL_Q = 0.707;
const NEUTRAL_Q_SNAP = 0.01;

/** The 0.05 slider steps skip 0.707, so the nearest step (0.70) selects it (KD-022). */
function setQ(raw: string): void {
  const q = parseFloat(raw);
  props.s.qFactor = Math.abs(q - NEUTRAL_Q) < NEUTRAL_Q_SNAP ? NEUTRAL_Q : q;
}

function pickBasic(cutoff: number): void {
  props.s.cutoff = cutoff;
  setNodeConfigMode('basic');
}

function redraw(): void {
  if (props.adv) drawHpfCurve(canvas.value, Number(props.s.cutoff));
}

onMounted(() => {
  window.setTimeout(redraw, 10);
});
watch(() => props.s.cutoff, redraw);
</script>

<template>
  <div v-if="!adv" style="display:flex; flex-direction:column; gap:14px;">
    <div class="ra-param-card">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Desk Rumble &amp; Plosive Filter</span><HelpBtn k="hpf_cutoff" /></span>
        <span id="val-hpf-basic" class="ra-param-val">{{ s.cutoff }} Hz</span>
      </div>
      <div class="ra-seg-options">
        <button class="ra-seg-opt-btn" :class="{ 'is-active': s.cutoff === 65 }" @click="pickBasic(65)">Gentle (65 Hz)</button>
        <button class="ra-seg-opt-btn" :class="{ 'is-active': s.cutoff === 85 }" @click="pickBasic(85)">Standard (85 Hz)</button>
        <button class="ra-seg-opt-btn" :class="{ 'is-active': s.cutoff === 110 }" @click="pickBasic(110)">Heavy Bump Cut (110 Hz)</button>
      </div>
    </div>
  </div>

  <div v-else style="display: flex; gap: 18px;">
    <div style="flex: 1; height: 140px; background: #090b10; border-radius: 6px; border: 1px solid var(--border);">
      <canvas id="hpf-canvas" ref="canvas" style="width: 100%; height: 100%; display: block;"></canvas>
    </div>
    <div style="width: 260px; display: flex; flex-direction: column; gap: 12px;">
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Cutoff Frequency</span><HelpBtn k="hpf_cutoff" /></span>
          <span id="val-hpf-cut" class="ra-param-val">{{ s.cutoff }} Hz</span>
        </div>
        <input type="range" class="ra-param-slider" min="20" max="300" step="5" :value="s.cutoff" @input="s.cutoff = parseInt(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Filter Slope</span><HelpBtn k="hpf_slope" /></span>
        </div>
        <select class="ra-form-select" @change="s.slope = val($event)">
          <option v-for="o in SLOPES" :key="o[0]" :value="o[0]" :selected="s.slope === o[0]">{{ o[1] }}</option>
        </select>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Q Resonance Factor</span><HelpBtn k="hpf_q" /></span>
          <span id="val-hpf-q" class="ra-param-val">{{ Number(s.qFactor ?? 0.707).toFixed(3) }}</span>
        </div>
        <input type="range" class="ra-param-slider" min="0.5" max="2.0" step="0.05" :value="s.qFactor" @input="setQ(val($event))">
      </div>
    </div>
  </div>
</template>
