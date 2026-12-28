<script setup lang="ts">
// Port of NodeLiveReadoutBuilder.compCard() + NodeTelemetryReadoutPresenter.updateComp().
import { computed } from 'vue';
import { CompressorUiConstants } from '../../constants/dspUiConstants';
import { bridge } from '../../workstation/wsState';
import { compMetrics, dbText, lufsText } from '../../workstation/liveTelemetry';

const m = computed(() => compMetrics(bridge.latestTelemetry));
const led = computed(() => {
  const x = m.value;
  if (!x) return { text: 'STANDBY', active: false, warn: false };
  if (x[CompressorUiConstants.TELEM_IS_COMPRESSING]) return { text: 'COMPRESSING', active: true, warn: false };
  if (x[CompressorUiConstants.TELEM_IS_BOOSTING_WHISPERS]) return { text: 'WHISPER LIFT', active: false, warn: true };
  return { text: 'TRACKING', active: true, warn: false };
});
const eff = computed(() => {
  const x = m.value;
  const t = x ? x[CompressorUiConstants.TELEM_EFFECTIVE_THRESH_DB] : null;
  const r = x ? x[CompressorUiConstants.TELEM_EFFECTIVE_RATIO] : null;
  return typeof t === 'number' && typeof r === 'number' ? `${t.toFixed(1)} dB · ${r.toFixed(2)}:1` : '--';
});
const pills = computed(() => {
  const x = m.value;
  return [
    { id: 'comp-live-lufs', label: 'Momentary Loudness (M)', text: x ? lufsText(x[CompressorUiConstants.TELEM_MOMENTARY_LUFS]) : CompressorUiConstants.LUFS_NO_READING_TEXT },
    { id: 'comp-live-gr', label: 'Gain Reduction', text: x ? dbText(x[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB], 'dB') : '-- dB' },
    { id: 'comp-live-in', label: 'Detector Input', text: x ? dbText(x[CompressorUiConstants.TELEM_INPUT_DBFS], 'dBFS') : '-- dBFS' },
    { id: 'comp-live-out', label: 'Node Output', text: x ? dbText(x[CompressorUiConstants.TELEM_OUTPUT_DBFS], 'dBFS') : '-- dBFS' },
    { id: 'comp-live-eff', label: 'Effective Curve', text: x ? eff.value : '--' },
  ];
});
</script>

<template>
  <div class="ra-dsp-live-card">
    <div class="ra-dsp-live-header">
      <span>Live Compressor Telemetry</span>
      <span id="comp-live-state" class="ra-diag-led" :class="{ 'is-active': led.active, 'is-warn': led.warn }">{{ led.text }}</span>
    </div>
    <div class="ra-dsp-live-grid">
      <div v-for="p in pills" :key="p.id" class="ra-dsp-live-pill">
        <span class="ra-dsp-live-pill-label"><span>{{ p.label }}</span></span>
        <span :id="p.id" class="ra-dsp-live-pill-val">{{ p.text }}</span>
      </div>
    </div>
  </div>
</template>
