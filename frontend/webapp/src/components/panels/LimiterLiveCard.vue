<script setup lang="ts">
// Port of NodeLiveReadoutBuilder.limiterCard() + NodeTelemetryReadoutPresenter.updateLimiter().
import { computed } from 'vue';
import { LimiterUiConstants } from '../../constants/dspUiConstants';
import { bridge } from '../../workstation/wsState';
import { dbText, limiterMetrics } from '../../workstation/liveTelemetry';

const m = computed(() => limiterMetrics(bridge.latestTelemetry));
const led = computed(() => {
  const x = m.value;
  if (!x) return { text: 'STANDBY', active: false, warn: false };
  if (x[LimiterUiConstants.TELEM_IS_LIMITING]) return { text: 'LIMITING', active: false, warn: true };
  return { text: 'TRANSPARENT', active: true, warn: false };
});
const pills = computed(() => {
  const x = m.value;
  return [
    { id: 'lim-live-in-tp', label: 'Input True Peak', text: x ? dbText(x[LimiterUiConstants.TELEM_INPUT_TRUE_PEAK_DBTP], 'dBTP') : LimiterUiConstants.NO_READING_DBTP_TEXT },
    { id: 'lim-live-out-tp', label: 'Output True Peak', text: x ? dbText(x[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP], 'dBTP') : LimiterUiConstants.NO_READING_DBTP_TEXT },
    { id: 'lim-live-headroom', label: 'Headroom to 0 dBFS', text: x ? dbText(x[LimiterUiConstants.TELEM_HEADROOM_DB], 'dB') : LimiterUiConstants.NO_READING_DB_TEXT },
    { id: 'lim-live-gr', label: 'Gain Reduction', text: x ? dbText(x[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB') : LimiterUiConstants.NO_READING_DB_TEXT },
  ];
});
</script>

<template>
  <div class="ra-dsp-live-card">
    <div class="ra-dsp-live-header">
      <span>Live Limiter Telemetry</span>
      <span id="lim-live-state" class="ra-diag-led" :class="{ 'is-active': led.active, 'is-warn': led.warn }">{{ led.text }}</span>
    </div>
    <div class="ra-dsp-live-grid">
      <div v-for="p in pills" :key="p.id" class="ra-dsp-live-pill">
        <span class="ra-dsp-live-pill-label"><span>{{ p.label }}</span></span>
        <span :id="p.id" class="ra-dsp-live-pill-val">{{ p.text }}</span>
      </div>
    </div>
  </div>
</template>
