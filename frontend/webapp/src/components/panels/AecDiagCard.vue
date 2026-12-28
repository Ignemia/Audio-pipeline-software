<script setup lang="ts">
// Port of the AEC diag card markup + Phase2WorkstationBridge._updatePopupNodeTelemetry('aec').
import { computed } from 'vue';
import { AecUiConstants } from '../../constants/dspUiConstants';
import { num } from '../../workstation/apiValues';
import { toggleAecEchoTestBurst } from '../../workstation/wsTransport';
import { bridge } from '../../workstation/wsState';


const view = computed(() => {
  const telem = bridge.latestTelemetry;
  if (!telem) {
    return {
      loop: '-120.0 dBFS', loopLed: 'LOOP IDLE', loopActive: false, delay: '-- ms · SEARCHING', erle: '0.0 dB',
      dtd: 'STANDBY (NO SPEAKER REF)', dtdWarn: false, dtdActive: false, howl: 'CLEAR', howlWarn: false, howlActive: false,
      derev: '-0.0 dB',
    };
  }
  const map = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  const c = ((map.aec || {}).custom_metrics as Record<string, unknown>) || {};
  const idle = !c[AecUiConstants.TELEM_LOOPBACK_ACTIVE] || c[AecUiConstants.TELEM_STATE] === AecUiConstants.STATE_IDLE;
  const loopActive = Boolean(c[AecUiConstants.TELEM_LOOPBACK_ACTIVE]);
  const dtdOn = Boolean(c.dtd_active);
  const howlBins = num(c[AecUiConstants.TELEM_HOWL_BINS], 0);
  return {
    loop: `${num(c[AecUiConstants.TELEM_LOOPBACK_DBFS], -120.0).toFixed(1)} dBFS`,
    loopLed: loopActive ? 'LOOP ACTIVE' : 'LOOP IDLE',
    loopActive,
    delay: idle ? 'Idle (no speaker signal)' : `${num(c.estimated_delay_ms, 0).toFixed(1)} ms · ${c.delay_locked ? 'LOCKED' : 'SEARCHING'}`,
    erle: idle ? '-- (Idle)' : `${num(c[AecUiConstants.TELEM_ERLE_DB], 0).toFixed(1)} dB`,
    dtd: idle ? 'STANDBY (NO SPEAKER REF)' : dtdOn ? 'VOICE PROTECTED (DOUBLE-TALK)' : 'ADAPTING FILTER',
    dtdWarn: !idle && dtdOn,
    dtdActive: !idle && !dtdOn && loopActive,
    howl: howlBins > 0 ? `NOTCHING (${howlBins})` : 'CLEAR',
    howlWarn: howlBins > 0,
    howlActive: howlBins === 0,
    derev: `-${num(c[AecUiConstants.TELEM_DEREVERB_DB], 0).toFixed(1)} dB`,
  };
});
</script>

<template>
  <div class="ra-aec-diag-card">
    <div class="ra-aec-diag-header">
      <span>Live Speaker Loopback &amp; Echo Telemetry</span>
      <span id="aec-diag-loop-led" class="ra-diag-led" :class="{ 'is-active': view.loopActive }">{{ view.loopLed }}</span>
    </div>
    <div class="ra-aec-diag-grid">
      <div class="ra-aec-diag-pill">
        <span class="ra-aec-diag-pill-label"><span>Loopback Level</span></span>
        <span id="aec-diag-loopback" class="ra-aec-diag-pill-val">{{ view.loop }}</span>
      </div>
      <div class="ra-aec-diag-pill">
        <span class="ra-aec-diag-pill-label"><span>Auto Delay</span></span>
        <span id="aec-diag-delay" class="ra-aec-diag-pill-val">{{ view.delay }}</span>
      </div>
      <div class="ra-aec-diag-pill">
        <span class="ra-aec-diag-pill-label"><span>Echo Return Loss (ERLE)</span></span>
        <span id="aec-diag-erle" class="ra-aec-diag-pill-val">{{ view.erle }}</span>
      </div>
      <div class="ra-aec-diag-pill">
        <span class="ra-aec-diag-pill-label"><span>Double-Talk Detector</span></span>
        <span id="aec-diag-dtd" class="ra-diag-led" :class="{ 'is-warn': view.dtdWarn, 'is-active': view.dtdActive }">{{ view.dtd }}</span>
      </div>
      <div class="ra-aec-diag-pill">
        <span class="ra-aec-diag-pill-label"><span>Howl Guard</span></span>
        <span id="aec-diag-howl" class="ra-diag-led" :class="{ 'is-warn': view.howlWarn, 'is-active': view.howlActive }">{{ view.howl }}</span>
      </div>
      <div class="ra-aec-diag-pill">
        <span class="ra-aec-diag-pill-label"><span>Room Dereverb</span></span>
        <span id="aec-diag-dereverb" class="ra-aec-diag-pill-val">{{ view.derev }}</span>
      </div>
    </div>
    <div class="ra-aec-diag-actions">
      <button id="btn-aec-echo-burst" type="button" class="ra-btn-echo-burst" :class="{ 'is-playing': bridge.burstPlaying }" @click="toggleAecEchoTestBurst()">
        {{ bridge.burstPlaying ? 'Stop Speaker Echo Test Burst' : 'Play Speaker Echo Test Burst' }}
      </button>
      <span class="ra-aec-diag-actions__hint">Plays 2.5s speech-band burst to speakers so WASAPI loopback &amp; ERLE can be verified live.</span>
    </div>
  </div>
</template>
