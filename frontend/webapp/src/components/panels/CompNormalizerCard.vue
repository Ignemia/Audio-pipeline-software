<script setup lang="ts">
// The live level display of the compressor's Basic view; empty while nothing is measured.
import { computed } from 'vue';
import { CompressorUiConstants } from '../../constants/compressorUiConstants';
import { SILENCE_TEXT } from '../../constants/levelMeterUiConstants';
import { compMetrics, dbText, levelPercent, lufsText } from '../../workstation/liveTelemetry';
import { numOrNull } from '../../workstation/apiValues';
import { signedText } from '../../workstation/minusSign';
import { liveTelemetry } from '../../workstation/telemetryAge';
import HelpBtn from './HelpBtn.vue';

defineProps<{ targetVolume: number }>();

/** The words of the pill for this gain reduction. */
function pillText(reductionDb: number | null): string {
  if (reductionDb === null) return '● No reading';
  return reductionDb < CompressorUiConstants.COMPRESSING_GAIN_REDUCTION_DB ? '● Compressing' : '● Live Signal';
}

const view = computed(() => {
  const telem = liveTelemetry.value;
  const reading = compMetrics(telem);
  const boostDb = numOrNull(reading?.[CompressorUiConstants.TELEM_WHISPER_BOOST_DB]);
  const reductionDb = numOrNull(reading?.[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB]);
  // The compressor's own level, else that of the output.
  const levelDb = numOrNull(reading?.[CompressorUiConstants.TELEM_OUTPUT_DBFS]) ?? telem?.output_rms_dbfs ?? null;
  const floorDb = CompressorUiConstants.METER_FLOOR_DB;
  return {
    pill: pillText(reductionDb),
    bar: levelDb === null ? '0' : `${Math.round(levelPercent(levelDb, floorDb))}%`,
    level: levelDb !== null && levelDb <= floorDb ? SILENCE_TEXT : dbText(levelDb, 'dB'),
    whisper: boostDb === null ? dbText(null, 'dB') : `+${boostDb.toFixed(1)} dB`,
    scream: dbText(reductionDb, 'dB'),
    loudness: lufsText(reading?.[CompressorUiConstants.TELEM_MOMENTARY_LUFS]),
  };
});
</script>

<template>
  <div class="ra-vocal-normalizer-card">
    <div class="ra-normalizer-header">
      <span class="ra-normalizer-title">
        <span>Dynamic Vocal Normalizer</span>
        <HelpBtn help-key="comp_whisper_boost" />
      </span>
      <span id="norm-status-pill" class="ra-normalizer-status-pill">{{ view.pill }}</span>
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
        <div class="ra-level-row__track"><div id="norm-live-bar" class="ra-level-row__fill" :style="{ width: view.bar }"></div></div>
        <span class="ra-level-row__value">{{ view.level }}</span>
      </div>
    </div>
    <div class="ra-normalizer-telemetry-row">
      <div class="ra-telem-pill ra-pill-whisper"><span>Whisper Lift:</span><strong id="telem-whisper-val">{{ view.whisper }}</strong></div>
      <div class="ra-telem-pill ra-pill-scream"><span>Scream Tamed:</span><strong id="telem-scream-val">{{ view.scream }}</strong></div>
      <div class="ra-telem-pill ra-pill-target"><span>Target Vocal Level:</span><strong id="telem-target-val">{{ signedText(targetVolume) }} dB</strong></div>
      <div class="ra-telem-pill ra-pill-lufs"><span>Momentary Loudness:</span><strong id="telem-comp-lufs">{{ view.loudness }}</strong></div>
    </div>
  </div>
</template>
