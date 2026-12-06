<script setup lang="ts">
import { computed } from 'vue';
import { OVERARCHING_PRESETS } from '../constants/presets';
import type { AuditionState, DspHealthState, EnvironmentState, GlobalState, HardwareTier } from '../types/pipeline';

const props = defineProps<{
  online: boolean;
  statusText: string;
  monitorActive: boolean;
  recordingActive: boolean;
  recordingElapsedSec: number;
  recordingCount: number;
  environment: EnvironmentState;
  dspHealth: DspHealthState | null;
  audition: AuditionState;
  globalState: GlobalState;
}>();

const emit = defineEmits<{
  (e: 'toggle-monitor'): void;
  (e: 'toggle-record'): void;
  (e: 'reset-audition'): void;
  (e: 'cycle-tier', next: HardwareTier): void;
  (e: 'open-global'): void;
}>();

const healthClass = computed(() => {
  if (!props.dspHealth) return '';
  if (props.dspHealth.bypassed_nodes.length > 0 || props.dspHealth.total_failures > 0) return 'is-danger';
  return props.dspHealth.degraded ? 'is-warn' : 'is-ok';
});

const healthLabel = computed(() => {
  if (!props.dspHealth) return 'DSP Healthy';
  if (props.dspHealth.bypassed_nodes.length > 0 || props.dspHealth.total_failures > 0) return 'DSP Faults';
  return props.dspHealth.degraded ? 'DSP Degraded' : 'DSP Healthy';
});

const presetLabel = computed(
  () => OVERARCHING_PRESETS[props.globalState.activeOverarching]?.label ?? props.globalState.activeOverarching
);

const hwLabel = computed(() => {
  if (props.globalState.hardwareTier === 'budget') return 'PC: Budget PC';
  if (props.globalState.hardwareTier === 'mid') return 'PC: Mid-Tier PC';
  return 'PC: High-Tier Rig';
});

const auditionLabel = computed(() => {
  if (props.audition.selected_node_ids.length === 1 && props.audition.selected_node_ids[0] === 'output') {
    return 'Master Output';
  }
  return props.audition.selected_node_ids.join(' + ');
});

function cycleTier(): void {
  const order: HardwareTier[] = ['budget', 'mid', 'high'];
  const idx = order.indexOf(props.globalState.hardwareTier);
  emit('cycle-tier', order[(idx + 1) % order.length]);
}
</script>

<template>
  <div class="ra-mini-top-bar">
    <div class="ra-brand-label">
      <span class="ra-brand-square" />
      <span>ResonantAudio</span>
    </div>

    <div class="ra-top-status-group">
      <div id="live-telemetry-pill" class="ra-top-pill" title="Live Python Audio Engine Telemetry">
        <span id="live-backend-dot" class="ra-top-dot" :class="online ? 'is-online' : ''" />
        <span id="live-telemetry-text">{{ statusText }}</span>
      </div>

      <div v-if="dspHealth" id="dsp-health-pill" class="ra-top-pill">
        <span id="dsp-health-dot" class="ra-top-dot" :class="healthClass" />
        <span id="dsp-health-label">{{ healthLabel }}</span>
      </div>

      <div v-if="environment.implemented_only" id="top-bar-env-pill" class="ra-top-pill">
        <span class="ra-top-dot is-ok" />
        <span id="top-bar-env-label">{{ environment.label }}</span>
      </div>

      <button
        id="btn-live-monitor"
        type="button"
        class="ra-top-pill"
        :class="{ 'is-active': monitorActive }"
        @click="emit('toggle-monitor')"
      >
        <span>🎧 Monitor: <b id="live-monitor-label">{{ monitorActive ? 'ON' : 'OFF' }}</b></span>
      </button>

      <button
        id="btn-live-record"
        type="button"
        class="ra-top-pill"
        :class="{ 'is-recording': recordingActive }"
        @click="emit('toggle-record')"
      >
        <span class="ra-top-dot is-danger" />
        <span id="live-record-label">{{ recordingActive ? `Stop (${recordingElapsedSec}s)` : 'Rec A/B' }}</span>
      </button>

      <a id="btn-review-ab" href="review.html" class="ra-top-pill">
        <span>📊 Review A/B</span>
        <span id="live-rec-count" class="ra-rec-count">{{ recordingCount }}</span>
      </a>

      <button id="audition-status" type="button" class="ra-top-pill" @click="emit('reset-audition')">
        Monitoring: <span>{{ auditionLabel }}</span>
      </button>

      <button id="top-bar-hw-pill" type="button" class="ra-top-pill" @click="cycleTier">
        <span id="top-bar-hw-dot" class="ra-top-dot is-ok" />
        <span id="top-bar-hw-label">{{ hwLabel }}</span>
      </button>

      <button type="button" class="ra-top-pill" @click="emit('open-global')">
        <span>🎚️ Preset: <b id="top-bar-preset-label">{{ presetLabel }}</b></span>
      </button>

      <button id="top-bar-mode-btn" type="button" class="ra-top-pill" @click="emit('open-global')">
        <span id="top-bar-mode-dot" class="ra-top-dot" :class="globalState.appMode === 'adv' ? 'is-warn' : 'is-ok'" />
        <span>Mode: <b id="top-bar-mode-label">{{ globalState.appMode === 'adv' ? 'Advanced' : 'Basic' }}</b></span>
      </button>
    </div>
  </div>
</template>
