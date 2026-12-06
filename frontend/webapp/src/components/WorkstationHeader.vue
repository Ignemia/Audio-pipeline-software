<script setup lang="ts">
import { computed } from 'vue';
import { OVERARCHING_PRESETS } from '../constants/overarchingPresets';
import { healthPillView, summarizeDspHealth } from '../workstation/dspHealthSummary';
import { resetAuditionToMaster } from '../workstation/wsAudition';
import { cycleHardwareTier } from '../workstation/wsGraph';
import { openGlobalPopup } from '../workstation/wsGlobalPopup';
import { bridge, globalState, reviewHref } from '../workstation/wsState';
import { monitorButton, recordLabel, toggleMonitor, toggleRecord } from '../workstation/wsTransport';

const health = computed(() => healthPillView(summarizeDspHealth(bridge.latestDspHealth, bridge.latestDspErrors)));
const isTestEnv = computed(() => Boolean(bridge.environment.implemented_only));
const hwLabel = computed(() => {
  const t = globalState.hardwareTier;
  if (t === 'mid') return 'PC: Mid-Tier PC';
  if (t === 'budget') return 'PC: Budget PC';
  return 'PC: High-Tier Rig';
});
const presetLabel = computed(() => OVERARCHING_PRESETS[globalState.activeOverarching]?.label ?? 'Mic Close · Balanced');
</script>

<template>
  <div class="ra-mini-top-bar">
    <div class="ra-brand-label">
      <span style="display:inline-block; width:10px; height:10px; background:linear-gradient(135deg, #5e72e4, #11cdef); border-radius:3px;"></span>
      <span>ResonantAudio</span>
    </div>
    <div class="ra-top-status-group">
      <div id="live-telemetry-pill" class="ra-live-telemetry-pill" title="Live Python Audio Engine Telemetry (Peak dBFS &amp; DSP block time)">
        <span id="live-backend-dot" class="ra-live-dot" :class="`ra-${bridge.backendDot}`"></span>
        <span id="live-telemetry-text">{{ bridge.telemetryText }}</span>
      </div>
      <div
        id="dsp-health-pill"
        class="ra-dsp-health-pill"
        :class="health.stateClass"
        :style="{ display: health.visible ? 'inline-flex' : 'none' }"
        :title="health.title"
      >
        <span id="dsp-health-dot" class="ra-dsp-health-dot"></span>
        <span id="dsp-health-label">{{ health.label }}</span>
      </div>
      <div
        id="top-bar-env-pill"
        class="ra-env-mode-pill"
        :style="{ display: isTestEnv ? 'inline-flex' : 'none' }"
        title="Implemented-Only Testing Environment active: only real implemented DSP nodes can be used."
      >
        <span class="ra-env-dot"></span>
        <span id="top-bar-env-label">{{ typeof bridge.environment.label === 'string' && isTestEnv ? bridge.environment.label : 'Implemented-Only Test Env' }}</span>
      </div>
      <button id="btn-live-monitor" class="ra-live-pill-btn" :class="monitorButton.cls" title="Stream selected monitor audio directly into this browser page's active output device" @click="toggleMonitor()">
        <span>🎧 Monitor: <b id="live-monitor-label">{{ monitorButton.label }}</b></span>
      </button>
      <button id="btn-live-record" class="ra-live-pill-btn ra-live-rec-btn" :class="{ 'is-recording': bridge.isRecording }" title="Record Raw Mic + Selected Monitor WAV tracks side-by-side (auto-mutes live browser monitoring)" @click="toggleRecord()">
        <span class="ra-rec-dot"></span>
        <span id="live-record-label">{{ recordLabel }}</span>
      </button>
      <a id="btn-review-ab" class="ra-live-pill-btn ra-live-review-link" :href="reviewHref" title="Open Side-by-Side A/B Filter Review Page">
        <span>📊 Review A/B</span>
        <span id="live-rec-count" class="ra-rec-count-badge">{{ bridge.recCount }}</span>
      </a>
      <div
        id="audition-status"
        class="ra-audition-pill"
        title="Click to return to Master Output. Shift-Click any unlocked nodes (including Mic Input &amp; Virtual Output) to monitor only those nodes in connection order."
        @click="resetAuditionToMaster()"
      >
        Monitoring: <span>{{ bridge.auditionPillText }}</span>
      </div>
      <div id="top-bar-hw-pill" class="ra-hw-spec-pill" title="Detected Computer Hardware Setup. Click to cycle between Budget, Mid-Tier, and High-Tier test rigs." @click="cycleHardwareTier()">
        <span id="top-bar-hw-dot" class="ra-hw-dot" :class="`ra-dot-${globalState.hardwareTier}`"></span>
        <span id="top-bar-hw-label">{{ hwLabel }}</span>
      </div>
      <button class="ra-preset-pill-btn" title="Click to view or switch Overarching Pipeline Preset in Settings" @click="openGlobalPopup()">
        <span>🎚️ Preset: <b id="top-bar-preset-label">{{ presetLabel }}</b></span>
      </button>
      <button id="top-bar-mode-btn" class="ra-mode-badge-pill" title="Click to change Workstation Mode in Settings" @click="openGlobalPopup()">
        <span id="top-bar-mode-dot" class="ra-mode-dot" :class="globalState.appMode === 'adv' ? 'ra-dot-adv' : 'ra-dot-basic'"></span>
        <span>Mode: <b id="top-bar-mode-label">{{ globalState.appMode === 'adv' ? 'Advanced' : 'Basic' }}</b></span>
      </button>
    </div>
  </div>
</template>
