<script setup lang="ts">
// The live level display of the compressor's Basic view; an example moves while nothing is reported.
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { clampNumber } from '../../../../shared/src/types/common';
import { CompressorUiConstants } from '../../constants/compressorUiConstants';
import { SILENCE_TEXT } from '../../constants/levelMeterUiConstants';
import { compMetrics, levelPercent, lufsText, type Metrics } from '../../workstation/liveTelemetry';
import { signedText } from '../../workstation/minusSign';
import { bridge } from '../../workstation/wsState';
import HelpBtn from './HelpBtn.vue';

const props = defineProps<{ whisperBoost: number; yellTame: number; targetVolume: number }>();

// Animation of the Basic mode level normalizer.
const barWidth = ref('');
const levelText = ref('');
const livePill = ref<string | null>(null);
const liveWhisper = ref<string | null>(null);
const liveScream = ref<string | null>(null);
let animId: number | null = null;
let animTime = 0;

/** The level the display shows: the compressor's own, else the output's, else silence. */
function outputLevel(reading: Metrics | null, telem: Record<string, unknown>): number {
  const own = reading?.[CompressorUiConstants.TELEM_OUTPUT_DBFS];
  if (typeof own === 'number') return own;
  return typeof telem.output_rms_dbfs === 'number' ? telem.output_rms_dbfs : CompressorUiConstants.METER_FLOOR_DB;
}

/** One frame of the level display: live values, or an example while there are none. */
function frame(): void {
  animTime += 0.05;
  const telem = bridge.online ? bridge.latestTelemetry : null;
  if (telem) {
    const compReading = compMetrics(telem);
    const fullReading = compReading && Object.keys(compReading).length > 0 ? compReading : null;
    const outDb = outputLevel(fullReading, telem);
    const floorDb = CompressorUiConstants.METER_FLOOR_DB;
    levelText.value = outDb <= floorDb ? SILENCE_TEXT : `${outDb.toFixed(1)} dB`;
    barWidth.value = `${Math.round(levelPercent(outDb, floorDb))}%`;
    if (fullReading) {
      const boost = fullReading[CompressorUiConstants.TELEM_WHISPER_BOOST_DB];
      if (typeof boost === 'number') liveWhisper.value = `+${boost.toFixed(1)} dB`;
      const reduction = fullReading[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB];
      if (typeof reduction === 'number') {
        liveScream.value = `${reduction.toFixed(1)} dB`;
        const isCompressing = reduction < CompressorUiConstants.COMPRESSING_GAIN_REDUCTION_DB;
        livePill.value = isCompressing ? '● Compressing' : '● Live Signal';
      }
    }
  } else {
    const cycle = Math.sin(animTime * 1.8);
    const subCycle = Math.sin(animTime * 0.7);
    const raw = clampNumber(0.5 + 0.35 * cycle + 0.15 * subCycle, 0.08, 0.96);
    let out = raw;
    if (raw < 0.35) out += (props.whisperBoost / 12) * (0.42 - raw);
    else if (raw > 0.68) out -= (props.yellTame / 100) * (raw - 0.65);
    levelText.value = '';
    barWidth.value = `${Math.round(out * 100)}%`;
  }
  animId = requestAnimationFrame(frame);
}

// A changed Basic choice makes the reading it produced out of date.
watch(() => props.whisperBoost, () => {
  liveWhisper.value = null;
});
watch(() => props.yellTame, () => {
  liveScream.value = null;
});

const lufs = computed(() => {
  const compReading = compMetrics(bridge.latestTelemetry);
  return compReading ? lufsText(compReading[CompressorUiConstants.TELEM_MOMENTARY_LUFS]) : CompressorUiConstants.LUFS_NO_READING_TEXT;
});

onMounted(() => {
  animId = requestAnimationFrame(frame);
});
onBeforeUnmount(() => {
  if (animId) cancelAnimationFrame(animId);
});
</script>

<template>
  <div class="ra-vocal-normalizer-card">
    <div class="ra-normalizer-header">
      <span class="ra-normalizer-title">
        <span>Dynamic Vocal Normalizer</span>
        <HelpBtn help-key="comp_whisper_boost" />
      </span>
      <span id="norm-status-pill" class="ra-normalizer-status-pill">{{ livePill ?? '● Uniform Output' }}</span>
    </div>
    <div class="ra-normalizer-visual-wrap">
      <div class="ra-normalizer-meter-lane">
        <div class="ra-normalizer-zone ra-zone-whisper">Whispers</div>
        <div class="ra-normalizer-zone ra-zone-target">Target Window</div>
        <div class="ra-normalizer-zone ra-zone-scream">Yells / Screams</div>
        <div class="ra-normalizer-target-marker"></div>
      </div>
      <div class="ra-level-row">
        <span>Your level</span>
        <div class="ra-level-row__track"><div id="norm-live-bar" class="ra-level-row__fill" :style="barWidth ? { width: barWidth } : undefined"></div></div>
        <span class="ra-level-row__value">{{ levelText }}</span>
      </div>
    </div>
    <div class="ra-normalizer-telemetry-row">
      <div class="ra-telem-pill ra-pill-whisper"><span>Whisper Lift:</span><strong id="telem-whisper-val">{{ liveWhisper ?? `+${whisperBoost.toFixed(1)} dB` }}</strong></div>
      <div class="ra-telem-pill ra-pill-scream"><span>Scream Tamed:</span><strong id="telem-scream-val">{{ liveScream ?? `-${(yellTame * 0.12).toFixed(1)} dB` }}</strong></div>
      <div class="ra-telem-pill ra-pill-target"><span>Target Vocal Level:</span><strong id="telem-target-val">{{ signedText(targetVolume) }} dB</strong></div>
      <div class="ra-telem-pill ra-pill-lufs"><span>Momentary Loudness:</span><strong id="telem-comp-lufs">{{ lufs }}</strong></div>
    </div>
  </div>
</template>
