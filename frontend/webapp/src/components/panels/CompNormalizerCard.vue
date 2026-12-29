<script setup lang="ts">
// The live level display of the compressor's Basic view; an example moves while nothing is reported.
import { computed, ref } from 'vue';
import { clampNumber } from '../../../../shared/src/types/common';
import { CompressorUiConstants } from '../../constants/compressorUiConstants';
import { SILENCE_TEXT } from '../../constants/levelMeterUiConstants';
import { compMetrics, dbText, levelPercent, lufsText } from '../../workstation/liveTelemetry';
import type { Metrics, TelemetryPacket } from '../../workstation/telemetryPacket';
import { numOrNull } from '../../workstation/apiValues';
import { signedText } from '../../workstation/minusSign';
import { liveTelemetry } from '../../workstation/telemetryAge';
import HelpBtn from './HelpBtn.vue';
import { useAnimationLoop } from '../../workstation/useAnimationLoop';

const props = defineProps<{ whisperBoost: number; yellTame: number; targetVolume: number }>();

// Animation of the Basic mode level normalizer.
const barWidth = ref('');
const levelText = ref('');
const NO_VALUE = dbText(null, 'dB');
const pillText = ref('');
const whisperText = ref(NO_VALUE);
const screamText = ref(NO_VALUE);
let animTime = 0;

/** The level the display shows: the compressor's own, else the output's, else silence. */
function outputLevel(reading: Metrics | null, telem: TelemetryPacket): number {
  const own = reading?.[CompressorUiConstants.TELEM_OUTPUT_DBFS];
  if (typeof own === 'number') return own;
  return telem.output_rms_dbfs ?? CompressorUiConstants.METER_FLOOR_DB;
}

/** Show what the compressor measured; dashes while it reports nothing. */
function showCompressorReading(reading: Metrics | null): void {
  const boost = numOrNull(reading?.[CompressorUiConstants.TELEM_WHISPER_BOOST_DB]);
  const reduction = numOrNull(reading?.[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB]);
  whisperText.value = boost === null ? NO_VALUE : `+${boost.toFixed(1)} dB`;
  screamText.value = dbText(reduction, 'dB');
  if (reduction === null) pillText.value = '● No reading';
  else pillText.value = reduction < CompressorUiConstants.COMPRESSING_GAIN_REDUCTION_DB ? '● Compressing' : '● Live Signal';
}

/** One frame of the level display: live values, or an example while there are none. */
function frame(): void {
  animTime += 0.05;
  const telem = liveTelemetry.value;
  if (telem) {
    const compReading = compMetrics(telem);
    const fullReading = compReading && Object.keys(compReading).length > 0 ? compReading : null;
    const outDb = outputLevel(fullReading, telem);
    const floorDb = CompressorUiConstants.METER_FLOOR_DB;
    levelText.value = outDb <= floorDb ? SILENCE_TEXT : `${outDb.toFixed(1)} dB`;
    barWidth.value = `${Math.round(levelPercent(outDb, floorDb))}%`;
    showCompressorReading(fullReading);
  } else {
    showCompressorReading(null);
    const cycle = Math.sin(animTime * 1.8);
    const subCycle = Math.sin(animTime * 0.7);
    const raw = clampNumber(0.5 + 0.35 * cycle + 0.15 * subCycle, 0.08, 0.96);
    let out = raw;
    if (raw < 0.35) out += (props.whisperBoost / 12) * (0.42 - raw);
    else if (raw > 0.68) out -= (props.yellTame / 100) * (raw - 0.65);
    levelText.value = '';
    barWidth.value = `${Math.round(out * 100)}%`;
  }
}

const lufs = computed(() => {
  const compReading = compMetrics(liveTelemetry.value);
  return compReading ? lufsText(compReading[CompressorUiConstants.TELEM_MOMENTARY_LUFS]) : CompressorUiConstants.LUFS_NO_READING_TEXT;
});

useAnimationLoop(frame);
</script>

<template>
  <div class="ra-vocal-normalizer-card">
    <div class="ra-normalizer-header">
      <span class="ra-normalizer-title">
        <span>Dynamic Vocal Normalizer</span>
        <HelpBtn help-key="comp_whisper_boost" />
      </span>
      <span id="norm-status-pill" class="ra-normalizer-status-pill">{{ pillText }}</span>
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
      <div class="ra-telem-pill ra-pill-whisper"><span>Whisper Lift:</span><strong id="telem-whisper-val">{{ whisperText }}</strong></div>
      <div class="ra-telem-pill ra-pill-scream"><span>Scream Tamed:</span><strong id="telem-scream-val">{{ screamText }}</strong></div>
      <div class="ra-telem-pill ra-pill-target"><span>Target Vocal Level:</span><strong id="telem-target-val">{{ signedText(targetVolume) }} dB</strong></div>
      <div class="ra-telem-pill ra-pill-lufs"><span>Momentary Loudness:</span><strong id="telem-comp-lufs">{{ lufs }}</strong></div>
    </div>
  </div>
</template>
