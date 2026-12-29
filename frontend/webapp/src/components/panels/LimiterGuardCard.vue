<script setup lang="ts">
// The live level display of the limiter's Basic view; an example moves while nothing is reported.
import { computed, ref } from 'vue';
import { LimiterUiConstants } from '../../constants/limiterUiConstants';
import { dbToMeterPct } from '../../workstation/limiterMeter';
import { SILENCE_TEXT } from '../../constants/levelMeterUiConstants';
import { limiterGuardText } from '../../workstation/limiterGuardText';
import { limiterMetrics } from '../../workstation/liveTelemetry';
import { bridge } from '../../workstation/wsState';
import HelpBtn from './HelpBtn.vue';
import { useAnimationLoop } from '../../workstation/useAnimationLoop';

const props = defineProps<{ ceiling: number; lookahead: number; isBypassed: boolean }>();

// Animation of the Basic mode Scream Guard.
const barWidth = ref('');
const levelText = ref('');
const limiting = ref(false);
const isMeasured = ref(false);
const reductionDb = ref(0);
const badgeText = computed(() => limiterGuardText({
  isBypassed: props.isBypassed, isMeasured: isMeasured.value, isLimiting: limiting.value, gainReductionDb: reductionDb.value,
}));
let animTime = 0;

/** One frame of the level display: live values, or an example while there are none. */
function frame(): void {
  animTime += 0.055;
  const ceilingDb = props.ceiling;
  const ceilPct = dbToMeterPct(ceilingDb);
  let peakDb = LimiterUiConstants.METER_MIN_DB;
  let grDb = 0.0;
  let isLimiting = false;
  const telem = bridge.online ? bridge.latestTelemetry : null;
  if (telem) {
    const limiterReading = limiterMetrics(telem);
    const outTp = limiterReading ? limiterReading[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP] : null;
    if (typeof outTp === 'number') peakDb = outTp;
    else if (typeof telem.output_peak_dbfs === 'number') peakDb = telem.output_peak_dbfs;
    isLimiting = !props.isBypassed && (Boolean(limiterReading && limiterReading[LimiterUiConstants.TELEM_IS_LIMITING]) || peakDb >= ceilingDb - LimiterUiConstants.LIMITING_MARGIN_DB);
    const reduction = limiterReading ? limiterReading[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB] : null;
    grDb = typeof reduction === 'number' ? Math.abs(reduction) : Math.max(0, peakDb - ceilingDb);
  } else {
    const spike = Math.pow(Math.max(0, Math.sin(animTime * 2.2)), 4);
    const base = 0.45 + 0.25 * Math.sin(animTime * 1.1);
    const speechPeak = Math.min(1.0, base + spike * 0.45);
    peakDb = 20.0 * Math.log10(Math.max(0.0001, speechPeak));
  }
  isMeasured.value = telem !== null;
  const barPct = dbToMeterPct(peakDb);
  barWidth.value = `${(props.isBypassed ? barPct : Math.min(ceilPct, barPct)).toFixed(1)}%`;
  if (!telem) levelText.value = '';
  else levelText.value = peakDb <= LimiterUiConstants.METER_MIN_DB ? SILENCE_TEXT : `${peakDb.toFixed(1)} dB`;
  limiting.value = isLimiting;
  reductionDb.value = grDb;
}

useAnimationLoop(frame);
</script>

<template>
  <div class="ra-scream-guard-card">
    <div class="ra-normalizer-header">
      <span class="ra-normalizer-title">
        <span>Brickwall Peak &amp; Scream Guard</span>
        <HelpBtn help-key="lim_ceiling" />
      </span>
      <span id="scream-blocked-badge" class="ra-scream-blocked-badge" :class="{ 'is-active': limiting }">
        <span id="scream-blocked-icon">{{ limiting ? '🛡️' : '●' }}</span> <span id="scream-blocked-text">{{ badgeText }}</span>
      </span>
    </div>
    <div class="ra-level-row">
      <span>Your level</span>
      <div class="ra-scream-meter-lane">
        <div id="scream-live-bar" class="ra-scream-live-bar" :style="barWidth ? { width: barWidth } : undefined"></div>
        <div id="scream-ceiling-marker" class="ra-scream-ceiling-marker" :style="{ left: `${dbToMeterPct(ceiling).toFixed(1)}%` }">
          <div class="ra-scream-ceiling-tag">{{ ceiling.toFixed(1) }} dBFS</div>
        </div>
      </div>
      <span class="ra-level-row__value">{{ levelText }}</span>
    </div>
    <div class="ra-normalizer-telemetry-row">
      <div class="ra-telem-pill ra-pill-target"><span>Scream Ceiling:</span><strong id="telem-lim-ceil">{{ ceiling.toFixed(1) }} dBFS</strong></div>
      <div class="ra-telem-pill ra-pill-whisper"><span>Lookahead:</span><strong id="telem-lim-la">{{ lookahead.toFixed(1) }} ms</strong></div>
    </div>
  </div>
</template>
