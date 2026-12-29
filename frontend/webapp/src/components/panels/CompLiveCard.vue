<script setup lang="ts">
// Live loudness, gain reduction and levels of the compressor.
import { computed } from 'vue';
import { CompressorUiConstants } from '../../constants/compressorUiConstants';
import { bridge } from '../../workstation/wsState';
import { compMetrics, dbText, lufsText } from '../../workstation/liveTelemetry';

const metrics = computed(() => compMetrics(bridge.latestTelemetry));
const led = computed(() => {
  const reading = metrics.value;
  if (!reading) return { text: 'STANDBY', active: false, warn: false };
  if (reading[CompressorUiConstants.TELEM_IS_COMPRESSING]) return { text: 'COMPRESSING', active: true, warn: false };
  if (reading[CompressorUiConstants.TELEM_IS_BOOSTING_WHISPERS]) return { text: 'WHISPER LIFT', active: false, warn: true };
  return { text: 'TRACKING', active: true, warn: false };
});
const eff = computed(() => {
  const reading = metrics.value;
  const threshold = reading ? reading[CompressorUiConstants.TELEM_EFFECTIVE_THRESH_DB] : null;
  const ratio = reading ? reading[CompressorUiConstants.TELEM_EFFECTIVE_RATIO] : null;
  return typeof threshold === 'number' && typeof ratio === 'number' ? `${threshold.toFixed(1)} dB · ${ratio.toFixed(2)}:1` : '--';
});
const pills = computed(() => {
  const reading = metrics.value;
  return [
    { id: 'comp-live-lufs', label: 'Momentary Loudness (M)', text: reading ? lufsText(reading[CompressorUiConstants.TELEM_MOMENTARY_LUFS]) : CompressorUiConstants.LUFS_NO_READING_TEXT },
    { id: 'comp-live-gr', label: 'Gain Reduction', text: reading ? dbText(reading[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB') : '-- dB' },
    { id: 'comp-live-in', label: 'Detector Input', text: reading ? dbText(reading[CompressorUiConstants.TELEM_INPUT_DBFS], 'dBFS') : '-- dBFS' },
    { id: 'comp-live-out', label: 'Node Output', text: reading ? dbText(reading[CompressorUiConstants.TELEM_OUTPUT_DBFS], 'dBFS') : '-- dBFS' },
    { id: 'comp-live-eff', label: 'Effective Curve', text: reading ? eff.value : '--' },
  ];
});
</script>

<template>
  <div class="ra-live-card ra-live-card--dsp">
    <div class="ra-live-card__head">
      <span>Live Compressor Telemetry</span>
      <span id="comp-live-state" class="ra-diag-led" :class="{ 'is-active': led.active, 'is-warn': led.warn }">{{ led.text }}</span>
    </div>
    <div class="ra-dsp-live-grid">
      <div v-for="p in pills" :key="p.id" class="ra-live-card__tile">
        <span class="ra-live-card__label"><span>{{ p.label }}</span></span>
        <span :id="p.id" class="ra-live-card__value">{{ p.text }}</span>
      </div>
    </div>
  </div>
</template>
