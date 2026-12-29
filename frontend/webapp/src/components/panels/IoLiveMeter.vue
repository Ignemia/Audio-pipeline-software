<script setup lang="ts">
// Live level meter of the input and output nodes.
import { computed, ref, watch } from 'vue';
import { LevelMeterUiConstants } from '../../constants/dspUiConstants';
import { bridge } from '../../workstation/wsState';

const props = defineProps<{ isOut: boolean }>();
const dcText = ref('0.000000');
const headText = ref('0.0 dB');

const view = computed(() => {
  const telem = bridge.latestTelemetry;
  const { FLOOR_DBFS: floorDb, NO_LEVEL_DBFS: noLevelDb } = LevelMeterUiConstants;
  const noLevel = `${noLevelDb.toFixed(1)} dBFS`;
  if (!telem) return { peak: noLevel, rms: noLevel, width: '', led: 'SAFE', cls: 'is-active' };
  const key = props.isOut ? 'output' : 'input';
  const map = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
  const m = map[key] || {};
  const custom = (m.custom_metrics as Record<string, unknown>) || {};
  const fallbackPeak = telem[`${key}_peak_dbfs`];
  const fallbackRms = telem[`${key}_rms_dbfs`];
  const peakDb = typeof m.peak_dbfs === 'number' ? m.peak_dbfs : typeof fallbackPeak === 'number' ? fallbackPeak : noLevelDb;
  const rmsDb = typeof m.rms_dbfs === 'number' ? m.rms_dbfs : typeof fallbackRms === 'number' ? fallbackRms : noLevelDb;
  const clipCount = Number(custom.clipped_samples || 0);
  let led = 'SAFE';
  let cls = 'is-active';
  if (custom.is_clipping || peakDb >= -0.05) {
    led = clipCount > 0 ? `CLIPPING (${clipCount})` : 'CLIPPING';
    cls = 'is-clip';
  } else if (custom.cap_engaged) {
    led = 'CAP ENGAGED';
    cls = 'is-warn';
  }
  return {
    peak: `${peakDb.toFixed(1)} dBFS`,
    rms: `${rmsDb.toFixed(1)} dBFS`,
    width: `${Math.max(0, Math.min(100, ((peakDb - floorDb) / -floorDb) * 100)).toFixed(1)}%`,
    led,
    cls,
  };
});

// DC and headroom change only on a numeric metric, so the last reading stays.
watch(
  () => bridge.latestTelemetry,
  (telem) => {
    if (!telem) return;
    const map = (telem.node_metrics as Record<string, Record<string, unknown>>) || {};
    const custom = ((map[props.isOut ? 'output' : 'input'] || {}).custom_metrics as Record<string, unknown>) || {};
    if (typeof custom.dc_offset_est === 'number') dcText.value = custom.dc_offset_est.toFixed(6);
    if (typeof custom.headroom_db === 'number') headText.value = `${custom.headroom_db.toFixed(1)} dB`;
  },
  { immediate: true }
);
</script>

<template>
  <div class="ra-live-card">
    <div class="ra-live-card__head">
      <span>{{ isOut ? 'Virtual Output Level & Safety Meter' : 'Mic Input Level & Conditioning Meter' }}</span>
      <div class="ra-io-meter-metrics">
        <span>Peak: <strong id="io-live-peak">{{ view.peak }}</strong></span>
        <span>RMS: <strong id="io-live-rms">{{ view.rms }}</strong></span>
      </div>
      <span id="io-live-status-led" class="ra-diag-led" :class="view.cls">{{ view.led }}</span>
    </div>
    <div class="ra-io-meter-track">
      <div id="io-live-bar" class="ra-io-meter-fill" :style="view.width ? { width: view.width } : undefined"></div>
    </div>
    <div class="ra-io-meter-foot">
      <template v-if="isOut">
        <span>Headroom: <strong id="io-live-headroom">{{ headText }}</strong></span><span>Hardware Guard: [-1.0, +1.0]</span>
      </template>
      <template v-else>
        <span>DC Offset Est: <strong id="io-live-dc">{{ dcText }}</strong></span><span>5 Hz High-Pass Conditioning</span>
      </template>
    </div>
  </div>
</template>
