<script setup lang="ts">
// Live loudness, gain reduction and levels of the compressor.
import { computed } from 'vue';
import { liveTelemetry } from '../../workstation/telemetryAge';
import { dbText, lufsText } from '../../workstation/liveTelemetry';
import { compReading } from '../../workstation/nodeReadings';
import RaLivePills from './RaLivePills.vue';

const metrics = computed(() => compReading(liveTelemetry.value));
const led = computed(() => {
  const reading = metrics.value;
  if (!reading) return { text: 'STANDBY', active: false, warn: false };
  if (reading.isCompressing) return { text: 'COMPRESSING', active: true, warn: false };
  if (reading.isBoostingWhispers) return { text: 'WHISPER LIFT', active: false, warn: true };
  return { text: 'TRACKING', active: true, warn: false };
});
const eff = computed(() => {
  const reading = metrics.value;
  if (!reading || reading.effectiveThreshDb === null || reading.effectiveRatio === null) return '--';
  return `${reading.effectiveThreshDb.toFixed(1)} dB · ${reading.effectiveRatio.toFixed(2)}:1`;
});
const pills = computed(() => {
  const reading = metrics.value;
  return [
    { id: 'ra-comp-live-lufs', label: 'Momentary Loudness (M)', text: lufsText(reading?.momentaryLufs ?? null) },
    { id: 'ra-comp-live-gr', label: 'Gain Reduction', text: dbText(reading?.gainReductionDb ?? null, 'dB') },
    { id: 'ra-comp-live-in', label: 'Detector Input', text: dbText(reading?.inputDbfs ?? null, 'dBFS') },
    { id: 'ra-comp-live-out', label: 'Node Output', text: dbText(reading?.outputDbfs ?? null, 'dBFS') },
    { id: 'ra-comp-live-eff', label: 'Threshold / Ratio', text: eff.value },
  ];
});
</script>

<template>
  <div class="ra-live-card ra-live-card--dsp">
    <div class="ra-live-card__head">
      <span>Live Compressor Telemetry</span>
      <span id="ra-comp-live-state" class="ra-diag-led" :class="{ 'is-active': led.active, 'is-warn': led.warn }">{{ led.text }}</span>
    </div>
    <RaLivePills :pills="pills" />
  </div>
</template>
