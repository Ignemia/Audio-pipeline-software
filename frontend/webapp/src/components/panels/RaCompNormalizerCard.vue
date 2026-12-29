<script setup lang="ts">
// The live level display of the compressor's Basic view; empty while nothing is measured.
import { computed } from 'vue';
import { CompressorUiConstants } from '../../constants/compressorUiConstants';
import { SILENCE_TEXT } from '../../constants/levelMeterUiConstants';
import { dbText, levelPercent, lufsText } from '../../workstation/liveTelemetry';
import { signedText } from '../../workstation/minusSign';
import { compReading } from '../../workstation/nodeReadings';
import { liveTelemetry } from '../../workstation/telemetryAge';
import RaHelpBtn from './RaHelpBtn.vue';

defineProps<{ targetVolume: number }>();

/** The words of the pill for this gain reduction. */
function pillText(reductionDb: number | null): string {
  if (reductionDb === null) return '● No reading';
  return reductionDb < CompressorUiConstants.COMPRESSING_GAIN_REDUCTION_DB ? '● Compressing' : '● Live Signal';
}

const view = computed(() => {
  const telem = liveTelemetry.value;
  const reading = compReading(telem);
  const boostDb = reading?.whisperBoostDb ?? null;
  const reductionDb = reading?.gainReductionDb ?? null;
  // The compressor's own level, else that of the output.
  const levelDb = reading?.outputDbfs ?? telem?.output_rms_dbfs ?? null;
  const floorDb = CompressorUiConstants.METER_FLOOR_DB;
  return {
    pill: pillText(reductionDb),
    bar: levelDb === null ? '0' : `${Math.round(levelPercent(levelDb, floorDb))}%`,
    level: levelDb !== null && levelDb <= floorDb ? SILENCE_TEXT : dbText(levelDb, 'dB'),
    whisper: boostDb === null ? dbText(null, 'dB') : `+${boostDb.toFixed(1)} dB`,
    scream: dbText(reductionDb, 'dB'),
    loudness: lufsText(reading?.momentaryLufs ?? null),
  };
});
</script>

<template>
  <div class="ra-loudness">
    <div class="ra-loudness__header">
      <span class="ra-loudness__title">
        <span>Dynamic Vocal Normalizer</span>
        <RaHelpBtn help-key="comp_whisper_boost" />
      </span>
      <span id="ra-norm-status-pill" class="ra-loudness__status">{{ view.pill }}</span>
    </div>
    <div class="ra-loudness__visual">
      <div class="ra-loudness__lane">
        <div class="ra-loudness__zone ra-loudness__zone--whisper">Whispers</div>
        <div class="ra-loudness__zone ra-loudness__zone--target">Target Window</div>
        <div class="ra-loudness__zone ra-loudness__zone--scream">Yells / Screams</div>
        <div class="ra-loudness__target"></div>
      </div>
      <div class="ra-level-row">
        <span>Your level</span>
        <div class="ra-level-row__track"><div id="ra-norm-live-bar" class="ra-level-row__fill" :style="{ width: view.bar }"></div></div>
        <span class="ra-level-row__value">{{ view.level }}</span>
      </div>
    </div>
    <div class="ra-loudness__values">
      <div class="ra-loudness__value ra-loudness__value--whisper"><span>Whisper Lift:</span><strong id="ra-telem-whisper-val">{{ view.whisper }}</strong></div>
      <div class="ra-loudness__value ra-loudness__value--scream"><span>Scream Tamed:</span><strong id="ra-telem-scream-val">{{ view.scream }}</strong></div>
      <div class="ra-loudness__value ra-loudness__value--target"><span>Target Vocal Level:</span><strong id="ra-telem-target-val">{{ signedText(targetVolume) }} dB</strong></div>
      <div class="ra-loudness__value ra-loudness__value--lufs"><span>Momentary Loudness:</span><strong id="ra-telem-comp-lufs">{{ view.loudness }}</strong></div>
    </div>
  </div>
</template>
