<script setup lang="ts">
// Live echo cancellation diagnostics of the node dialog.
import { computed } from 'vue';
import { aecDiagView } from '../../workstation/aecDiagView';
import { burstPlayer } from '../../workstation/wsTransport';
import { liveTelemetry } from '../../workstation/telemetryAge';
import { bridge } from '../../workstation/wsState';

const view = computed(() => aecDiagView(liveTelemetry.value));
</script>

<template>
  <div class="ra-live-card ra-live-card--aec">
    <div class="ra-live-card__head">
      <span>Live Speaker Loopback &amp; Echo Telemetry</span>
      <span id="aec-diag-loop-led" class="ra-diag-led" :class="view.loopClass">{{ view.loopLed }}</span>
    </div>
    <div class="ra-aec-diag-grid">
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Loopback Level</span></span>
        <span id="aec-diag-loopback" class="ra-live-card__value">{{ view.loop }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Auto Delay</span></span>
        <span id="aec-diag-delay" class="ra-live-card__value">{{ view.delay }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Echo Return Loss (ERLE)</span></span>
        <span id="aec-diag-erle" class="ra-live-card__value">{{ view.erle }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Double-Talk Detector</span></span>
        <span id="aec-diag-dtd" class="ra-diag-led" :class="view.doubleTalkClass">{{ view.doubleTalk }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Howl Guard</span></span>
        <span id="aec-diag-howl" class="ra-diag-led" :class="view.howlClass">{{ view.howl }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Room Dereverb</span></span>
        <span id="aec-diag-dereverb" class="ra-live-card__value">{{ view.dereverb }}</span>
      </div>
    </div>
    <div class="ra-aec-diag-actions">
      <button id="btn-aec-echo-burst" type="button" class="ra-btn-echo-burst" :class="{ 'is-playing': bridge.burstPlaying }" @click="burstPlayer.toggle()">
        {{ bridge.burstPlaying ? 'Stop Speaker Echo Test Burst' : 'Play Speaker Echo Test Burst' }}
      </button>
      <span class="ra-aec-diag-actions__hint">Plays 2.5s speech-band burst to speakers so WASAPI loopback &amp; ERLE can be verified live.</span>
    </div>
  </div>
</template>
