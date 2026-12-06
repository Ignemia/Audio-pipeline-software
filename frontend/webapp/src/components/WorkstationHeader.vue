<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge, type PillTone } from '@shared/index';
import { OVERARCHING_PRESETS } from '../constants/presets';
import type { AuditionState, DspHealthState, EnvironmentState, GlobalState } from '../types/pipeline';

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
  (e: 'open-global'): void;
}>();

const healthTone = computed<PillTone>(() => {
  if (!props.dspHealth) return 'neutral';
  if (props.dspHealth.bypassed_nodes.length > 0 || props.dspHealth.total_failures > 0) return 'danger';
  return props.dspHealth.degraded ? 'warn' : 'ok';
});

const healthLabel = computed<string>(() => {
  if (!props.dspHealth) return 'DSP Status';
  if (props.dspHealth.bypassed_nodes.length > 0 || props.dspHealth.total_failures > 0) return 'DSP Faults';
  return props.dspHealth.degraded ? 'DSP Degraded' : 'DSP Healthy';
});

const presetLabel = computed<string>(
  () => OVERARCHING_PRESETS[props.globalState.activeOverarching]?.label ?? props.globalState.activeOverarching
);

const auditionText = computed<string>(() => {
  if (props.audition.selected_node_ids.length === 1 && props.audition.selected_node_ids[0] === 'output') {
    return 'Audition: Master Out';
  }
  return `Audition: ${props.audition.selected_node_ids.join(' + ')}`;
});
</script>

<template>
  <header class="ra-header">
    <div class="ra-header__brand">
      <span class="ra-header__logo-dot" />
      <span>ResonantAudio</span>
      <RaPillBadge
        pill-id="live-telemetry-pill"
        dot-id="live-backend-dot"
        label-id="live-telemetry-text"
        :label="statusText"
        :tone="online ? 'ok' : 'warn'"
      />
      <RaPillBadge
        pill-id="dsp-health-pill"
        dot-id="dsp-health-dot"
        label-id="dsp-health-label"
        :label="healthLabel"
        :tone="healthTone"
      />
      <RaPillBadge
        v-if="environment.implemented_only"
        pill-id="top-bar-env-pill"
        label-id="top-bar-env-label"
        :label="environment.label"
        tone="accent"
      />
    </div>

    <div class="ra-header__controls">
      <button
        id="btn-live-monitor"
        type="button"
        class="ra-btn ra-btn--sm"
        :class="{ 'ra-btn--success': monitorActive }"
        @click="emit('toggle-monitor')"
      >
        <span id="live-monitor-label">{{ monitorActive ? 'Stop Monitor' : 'Live Monitor' }}</span>
      </button>

      <button
        id="btn-live-record"
        type="button"
        class="ra-btn ra-btn--sm"
        :class="{ 'ra-btn--danger': recordingActive }"
        @click="emit('toggle-record')"
      >
        <span id="live-record-label">
          {{ recordingActive ? `Stop (${recordingElapsedSec}s)` : 'Record A/B' }}
        </span>
      </button>

      <a id="btn-review-ab" href="review.html" class="ra-btn ra-btn--sm">
        Review A/B (<span id="live-rec-count">{{ recordingCount }}</span>)
      </a>

      <button id="audition-status" type="button" class="ra-pill is-accent" @click="emit('reset-audition')">
        {{ auditionText }}
      </button>

      <button id="top-bar-mode-btn" type="button" class="ra-btn ra-btn--sm ra-btn--primary" @click="emit('open-global')">
        <span id="top-bar-preset-label">{{ presetLabel }}</span>
        <span id="top-bar-mode-label">· {{ globalState.appMode === 'adv' ? 'Adv' : 'Basic' }}</span>
      </button>
    </div>
  </header>
</template>
