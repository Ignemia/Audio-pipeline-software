<script setup lang="ts">
// Live true peaks, headroom and gain reduction of the limiter.
import { computed } from 'vue';
import { LimiterUiConstants } from '../../constants/limiterUiConstants';
import { liveTelemetry } from '../../workstation/telemetryAge';
import { dbText, limiterMetrics } from '../../workstation/liveTelemetry';
import LivePills from './LivePills.vue';

const metrics = computed(() => limiterMetrics(liveTelemetry.value));
const led = computed(() => {
  const reading = metrics.value;
  if (!reading) return { text: 'STANDBY', active: false, warn: false };
  if (reading[LimiterUiConstants.TELEM_IS_LIMITING]) return { text: 'LIMITING', active: false, warn: true };
  return { text: 'TRANSPARENT', active: true, warn: false };
});
const pills = computed(() => {
  const reading = metrics.value;
  return [
    { id: 'lim-live-in-tp', label: 'Input True Peak', text: reading ? dbText(reading[LimiterUiConstants.TELEM_INPUT_TRUE_PEAK_DBTP], 'dBTP') : LimiterUiConstants.NO_READING_DBTP_TEXT },
    { id: 'lim-live-out-tp', label: 'Output True Peak', text: reading ? dbText(reading[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP], 'dBTP') : LimiterUiConstants.NO_READING_DBTP_TEXT },
    { id: 'lim-live-headroom', label: 'Headroom to 0 dBFS', text: reading ? dbText(reading[LimiterUiConstants.TELEM_HEADROOM_DB], 'dB') : LimiterUiConstants.NO_READING_DB_TEXT },
    { id: 'lim-live-gr', label: 'Gain Reduction', text: reading ? dbText(reading[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB') : LimiterUiConstants.NO_READING_DB_TEXT },
  ];
});
</script>

<template>
  <div class="ra-live-card ra-live-card--dsp">
    <div class="ra-live-card__head">
      <span>Live Limiter Telemetry</span>
      <span id="lim-live-state" class="ra-diag-led" :class="{ 'is-active': led.active, 'is-warn': led.warn }">{{ led.text }}</span>
    </div>
    <LivePills :pills="pills" />
  </div>
</template>
