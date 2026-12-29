<script setup lang="ts">
// Live true peaks, headroom and gain reduction of the limiter.
import { computed } from 'vue';
import { liveTelemetry } from '../../workstation/telemetryAge';
import { dbText } from '../../workstation/liveTelemetry';
import { limiterReading } from '../../workstation/nodeReadings';
import RaLivePills from './RaLivePills.vue';

const metrics = computed(() => limiterReading(liveTelemetry.value));
const led = computed(() => {
  const reading = metrics.value;
  if (!reading) return { text: 'STANDBY', active: false, warn: false };
  if (reading.isLimiting) return { text: 'LIMITING', active: false, warn: true };
  return { text: 'TRANSPARENT', active: true, warn: false };
});
const pills = computed(() => {
  const reading = metrics.value;
  return [
    { id: 'ra-lim-live-in-tp', label: 'Input True Peak', text: dbText(reading?.inputTruePeakDbtp ?? null, 'dBTP') },
    { id: 'ra-lim-live-out-tp', label: 'Output True Peak', text: dbText(reading?.outputTruePeakDbtp ?? null, 'dBTP') },
    { id: 'ra-lim-live-headroom', label: 'Headroom to 0 dBFS', text: dbText(reading?.headroomDb ?? null, 'dB') },
    { id: 'ra-lim-live-gr', label: 'Gain Reduction', text: dbText(reading?.gainReductionDb ?? null, 'dB') },
  ];
});
</script>

<template>
  <div class="ra-live-card ra-live-card--dsp">
    <div class="ra-live-card__head">
      <span>Live Limiter Telemetry</span>
      <span id="ra-lim-live-state" class="ra-diag-led" :class="{ 'is-active': led.active, 'is-warn': led.warn }">{{ led.text }}</span>
    </div>
    <RaLivePills :pills="pills" />
  </div>
</template>
