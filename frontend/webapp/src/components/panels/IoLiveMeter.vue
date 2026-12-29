<script setup lang="ts">
// Live level meter of the input and output nodes.
import { computed } from 'vue';
import { LevelMeterUiConstants } from '../../constants/levelMeterUiConstants';
import { IO_TELEMETRY } from '../../constants/telemetryKeys';
import { ioReadings, levelPercent, nodeCustomMetrics, peakDbfs, rmsDbfs, type LevelSide } from '../../workstation/liveTelemetry';
import { bridge } from '../../workstation/wsState';

const props = defineProps<{ nodeId: LevelSide }>();
const isOut = computed(() => props.nodeId === 'output');

const view = computed(() => {
  const telem = bridge.latestTelemetry;
  const noLevel = `${LevelMeterUiConstants.NO_LEVEL_DBFS.toFixed(1)} dBFS`;
  if (!telem) return { peak: noLevel, rms: noLevel, width: '', led: 'SAFE', cls: 'is-active', ...ioReadings({}) };
  const custom = nodeCustomMetrics(telem, props.nodeId) ?? {};
  const peakDb = peakDbfs(telem, props.nodeId);
  const clipCount = Number(custom[IO_TELEMETRY.clippedSamples] || 0);
  let led = 'SAFE';
  let cls = 'is-active';
  if (custom[IO_TELEMETRY.isClipping] || peakDb >= LevelMeterUiConstants.CLIP_PEAK_DBFS) {
    led = clipCount > 0 ? `CLIPPING (${clipCount})` : 'CLIPPING';
    cls = 'is-clip';
  } else if (custom[IO_TELEMETRY.isCapEngaged]) {
    led = 'CAP ENGAGED';
    cls = 'is-warn';
  }
  return {
    peak: `${peakDb.toFixed(1)} dBFS`,
    rms: `${rmsDbfs(telem, props.nodeId).toFixed(1)} dBFS`,
    width: `${levelPercent(peakDb).toFixed(1)}%`,
    led,
    cls,
    ...ioReadings(custom),
  };
});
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
        <span>Headroom: <strong id="io-live-headroom">{{ view.headroom }}</strong></span><span>Hardware Guard: [-1.0, +1.0]</span>
      </template>
      <template v-else>
        <span>DC Offset Est: <strong id="io-live-dc">{{ view.dc }}</strong></span><span>5 Hz High-Pass Conditioning</span>
      </template>
    </div>
  </div>
</template>
