<script setup lang="ts">
// Live echo cancellation diagnostics of the node dialog.
import { computed } from 'vue';
import { AecUiConstants } from '../../constants/aecUiConstants';
import { num } from '../../workstation/apiValues';
import { isEchoIdle, type Metrics, nodeCustomMetrics } from '../../workstation/liveTelemetry';
import { burstPlayer } from '../../workstation/wsTransport';
import { bridge } from '../../workstation/wsState';


/** The delay the canceller works with, or that it has nothing to search. */
function delayText(metrics: Metrics, idle: boolean): string {
  if (idle) return 'Idle (no speaker signal)';
  const lock = metrics[AecUiConstants.TELEM_DELAY_LOCKED] ? 'LOCKED' : 'SEARCHING';
  return `${num(metrics[AecUiConstants.TELEM_DELAY_MS], 0).toFixed(1)} ms · ${lock}`;
}

/** What the double-talk detector does. */
function doubleTalkText(idle: boolean, isProtecting: boolean): string {
  if (idle) return 'STANDBY (NO SPEAKER REF)';
  return isProtecting ? 'VOICE PROTECTED (DOUBLE-TALK)' : 'ADAPTING FILTER';
}

const view = computed(() => {
  const metrics = nodeCustomMetrics(bridge.latestTelemetry, 'aec') ?? {};
  const idle = isEchoIdle(metrics);
  const loopActive = Boolean(metrics[AecUiConstants.TELEM_LOOPBACK_ACTIVE]);
  const dtdOn = Boolean(metrics[AecUiConstants.TELEM_DTD_ACTIVE]);
  const howlBins = num(metrics[AecUiConstants.TELEM_HOWL_BINS], 0);
  return {
    loop: `${num(metrics[AecUiConstants.TELEM_LOOPBACK_DBFS], -120.0).toFixed(1)} dBFS`,
    loopLed: loopActive ? 'LOOP ACTIVE' : 'LOOP IDLE',
    loopActive,
    delay: delayText(metrics, idle),
    erle: idle ? '-- (Idle)' : `${num(metrics[AecUiConstants.TELEM_ERLE_DB], 0).toFixed(1)} dB`,
    dtd: doubleTalkText(idle, dtdOn),
    dtdWarn: !idle && dtdOn,
    dtdActive: !idle && !dtdOn && loopActive,
    howl: howlBins > 0 ? `NOTCHING (${howlBins})` : 'CLEAR',
    howlWarn: howlBins > 0,
    howlActive: howlBins === 0,
    derev: `-${num(metrics[AecUiConstants.TELEM_DEREVERB_DB], 0).toFixed(1)} dB`,
  };
});
</script>

<template>
  <div class="ra-live-card ra-live-card--aec">
    <div class="ra-live-card__head">
      <span>Live Speaker Loopback &amp; Echo Telemetry</span>
      <span id="aec-diag-loop-led" class="ra-diag-led" :class="{ 'is-active': view.loopActive }">{{ view.loopLed }}</span>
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
        <span id="aec-diag-dtd" class="ra-diag-led" :class="{ 'is-warn': view.dtdWarn, 'is-active': view.dtdActive }">{{ view.dtd }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Howl Guard</span></span>
        <span id="aec-diag-howl" class="ra-diag-led" :class="{ 'is-warn': view.howlWarn, 'is-active': view.howlActive }">{{ view.howl }}</span>
      </div>
      <div class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>Room Dereverb</span></span>
        <span id="aec-diag-dereverb" class="ra-live-card__value">{{ view.derev }}</span>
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
