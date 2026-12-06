<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { RaHelpButton } from '@shared/index';
import { drawCompressorTransfer } from '../canvas/dynamicsMeters';
import { PARAM_CLARIFICATIONS } from '../constants/clarifications';
import { GATE_FLOOR_CHIPS, LIMITER_CEILING_CHIPS } from '../constants/presets';
import type { ConfigMode, NodeBaseState, NodeId } from '../types/pipeline';

const props = defineProps<{
  nodeId: NodeId;
  state: NodeBaseState;
  mode: ConfigMode;
  telemetry?: Record<string, unknown>;
}>();

const emit = defineEmits<{
  (e: 'param-change'): void;
  (e: 'calibrate-gate'): void;
}>();

const compCanvasRef = ref<HTMLCanvasElement | null>(null);
const gateEnvPct = computed(() => Math.max(0, Math.min(100, ((Number(props.telemetry?.env_db ?? -70) + 80) / 80) * 100)));
const gateGrDb = computed(() => Number(props.telemetry?.gr_db ?? 0).toFixed(1));
const compGrDb = computed(() => Number(props.telemetry?.gr_db ?? 0).toFixed(1));

function applyWhisperBoost(val: number): void {
  props.state.whisperBoost = val;
  props.state.thresh = Math.max(-36, Math.min(-12, -16 - val * 1.1));
  props.state.makeup = Math.max(0, Math.min(12, val * 0.75));
  emit('param-change');
}

function applyYellTame(val: number): void {
  props.state.yellTame = val;
  props.state.ratio = Number((2.0 + (val / 100) * 6.0).toFixed(1));
  props.state.attack = Number((18.0 - (val / 100) * 14.0).toFixed(1));
  emit('param-change');
}

function applyLimiterReaction(modeName: 'fast' | 'smooth'): void {
  props.state.reactionMode = modeName;
  if (modeName === 'fast') {
    props.state.lookahead = 1.5;
    props.state.holdMs = 0.5;
    props.state.release = 35.0;
  } else {
    props.state.lookahead = 3.0;
    props.state.holdMs = 1.0;
    props.state.release = 75.0;
  }
  emit('param-change');
}

function renderCompCurve(): void {
  if (props.nodeId !== 'comp') return;
  drawCompressorTransfer(
    compCanvasRef.value,
    Number(props.state.thresh ?? -20),
    Number(props.state.ratio ?? 3.5),
    Number(props.state.knee ?? 6),
    Number(props.telemetry?.input_db ?? -24)
  );
}

onMounted(renderCompCurve);
watch(() => [props.nodeId, props.state.thresh, props.state.ratio, props.state.knee, props.telemetry], renderCompCurve);
</script>

<template>
  <div v-if="nodeId === 'gate'" class="ra-ctrl-stack">
    <div class="ra-ctrl-card">
      <div class="ra-ctrl-row">
        <span>Room Threshold <RaHelpButton :item="PARAM_CLARIFICATIONS.gateThresh" /></span>
        <span class="ra-mono">{{ Number(state.thresh ?? -48).toFixed(1) }} dB</span>
      </div>
      <input type="range" class="ra-ctrl-slider" min="-80" max="0" step="0.5" :value="Number(state.thresh ?? -48)" @input="state.thresh = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />

      <div class="ra-ctrl-row">
        <span>Close Hysteresis <RaHelpButton :item="PARAM_CLARIFICATIONS.gateCloseThresh" /></span>
        <span class="ra-mono">{{ Number(state.closeThresh ?? -54).toFixed(1) }} dB</span>
      </div>
      <input type="range" class="ra-ctrl-slider" min="-85" max="-5" step="0.5" :value="Number(state.closeThresh ?? -54)" @input="state.closeThresh = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />

      <div class="ra-meter-bar">
        <div class="ra-meter-bar__fill" :style="{ width: `${gateEnvPct}%` }" />
      </div>
      <div class="ra-ctrl-row">
        <span id="gate-live-close-marker" class="ra-text-dim">Close {{ state.closeThresh }} dB</span>
        <span id="gate-live-eff-open-marker" class="ra-text-dim">Open {{ state.thresh }} dB</span>
        <span id="gate-live-floor-marker" class="ra-text-dim">Floor {{ state.floor }} dB</span>
        <span id="gate-live-gr" class="ra-mono">GR {{ gateGrDb }} dB</span>
      </div>

      <div class="ra-preset-bar">
        <button id="btn-gate-calibrate" type="button" class="ra-btn ra-btn--primary ra-btn--sm" @click="emit('calibrate-gate')">
          Calibrate Room Noise Floor
        </button>
        <button
          v-for="chip in GATE_FLOOR_CHIPS"
          :key="chip.db"
          type="button"
          class="ra-btn ra-btn--sm"
          :class="{ 'ra-btn--success': Number(state.floor) === chip.db }"
          @click="state.floor = chip.db; emit('param-change')"
        >
          {{ chip.label }}
        </button>
      </div>

      <template v-if="mode === 'adv'">
        <div class="ra-ctrl-grid">
          <div><div class="ra-ctrl-row"><span>Attack</span><span class="ra-mono">{{ state.attack }} ms</span></div><input type="range" class="ra-ctrl-slider" min="0.5" max="30" step="0.5" :value="Number(state.attack ?? 2)" @input="state.attack = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" /></div>
          <div><div class="ra-ctrl-row"><span>Hold</span><span class="ra-mono">{{ state.hold }} ms</span></div><input type="range" class="ra-ctrl-slider" min="10" max="500" step="10" :value="Number(state.hold ?? 150)" @input="state.hold = parseInt(($event.target as HTMLInputElement).value, 10); emit('param-change')" /></div>
          <div><div class="ra-ctrl-row"><span>Release</span><span class="ra-mono">{{ state.release }} ms</span></div><input type="range" class="ra-ctrl-slider" min="20" max="1000" step="10" :value="Number(state.release ?? 200)" @input="state.release = parseInt(($event.target as HTMLInputElement).value, 10); emit('param-change')" /></div>
        </div>
      </template>
    </div>
  </div>

  <div v-else-if="nodeId === 'comp'" class="ra-ctrl-stack">
    <div class="ra-ctrl-grid">
      <div class="ra-ctrl-card">
        <div class="ra-ctrl-row"><span>Boost Whispers <RaHelpButton :item="PARAM_CLARIFICATIONS.compWhisperBoost" /></span><span class="ra-mono">+{{ Number(state.whisperBoost ?? 4.5).toFixed(1) }} dB</span></div>
        <input type="range" class="ra-ctrl-slider" min="0" max="12" step="0.5" :value="Number(state.whisperBoost ?? 4.5)" @input="applyWhisperBoost(parseFloat(($event.target as HTMLInputElement).value))" />

        <div class="ra-ctrl-row"><span>Tame Yells <RaHelpButton :item="PARAM_CLARIFICATIONS.compYellTame" /></span><span class="ra-mono">{{ Math.round(Number(state.yellTame ?? 45)) }}%</span></div>
        <input type="range" class="ra-ctrl-slider" min="0" max="100" step="1" :value="Number(state.yellTame ?? 45)" @input="applyYellTame(parseFloat(($event.target as HTMLInputElement).value))" />

        <div class="ra-ctrl-row"><span>Gain Reduction</span><span class="ra-mono">{{ compGrDb }} dB</span></div>
      </div>

      <div class="ra-ctrl-card">
        <canvas ref="compCanvasRef" width="240" height="140" />
        <template v-if="mode === 'adv'">
          <div class="ra-ctrl-row"><span>Threshold</span><span class="ra-mono">{{ state.thresh }} dB</span></div>
          <input type="range" class="ra-ctrl-slider" min="-45" max="-5" step="0.5" :value="Number(state.thresh ?? -20)" @input="state.thresh = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
          <div class="ra-ctrl-row"><span>Ratio</span><span class="ra-mono">{{ state.ratio }}:1</span></div>
          <input type="range" class="ra-ctrl-slider" min="1.2" max="12" step="0.1" :value="Number(state.ratio ?? 3.5)" @input="state.ratio = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
        </template>
      </div>
    </div>
  </div>

  <div v-else-if="nodeId === 'limiter'" class="ra-ctrl-stack">
    <div class="ra-ctrl-card">
      <div class="ra-ctrl-row"><span>Ceiling <RaHelpButton :item="PARAM_CLARIFICATIONS.limiterCeiling" /></span><span class="ra-mono">{{ Number(state.ceiling ?? -1).toFixed(1) }} dBTP</span></div>
      <input type="range" class="ra-ctrl-slider" min="-6" max="0" step="0.1" :value="Number(state.ceiling ?? -1)" @input="state.ceiling = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      <div class="ra-preset-bar">
        <button v-for="c in LIMITER_CEILING_CHIPS" :key="c.db" type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': Number(state.ceiling) === c.db }" @click="state.ceiling = c.db; emit('param-change')">{{ c.label }}</button>
      </div>
      <div class="ra-ctrl-row">
        <span>Reaction Style</span>
        <div class="ra-flex-row">
          <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': state.reactionMode === 'fast' }" @click="applyLimiterReaction('fast')">Fast Shield</button>
          <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': state.reactionMode === 'smooth' }" @click="applyLimiterReaction('smooth')">Smooth Master</button>
        </div>
      </div>
      <template v-if="mode === 'adv'">
        <div class="ra-ctrl-row"><span>Lookahead</span><span class="ra-mono">{{ state.lookahead }} ms</span></div>
        <input type="range" class="ra-ctrl-slider" min="0" max="5" step="0.25" :value="Number(state.lookahead ?? 1.5)" @input="state.lookahead = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
        <div class="ra-ctrl-row"><span>Release</span><span class="ra-mono">{{ state.release }} ms</span></div>
        <input type="range" class="ra-ctrl-slider" min="10" max="250" step="5" :value="Number(state.release ?? 35)" @input="state.release = parseFloat(($event.target as HTMLInputElement).value); emit('param-change')" />
      </template>
    </div>
  </div>
</template>
