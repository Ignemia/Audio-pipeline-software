<script setup lang="ts">
// The live level display of the limiter's Basic view; empty while nothing is measured.
import { computed } from 'vue';
import { LimiterUiConstants } from '../../constants/limiterUiConstants';
import { SILENCE_TEXT } from '../../constants/levelMeterUiConstants';
import { numOrNull } from '../../workstation/apiValues';
import { limiterGuardText } from '../../workstation/limiterGuardText';
import { dbToMeterPct } from '../../workstation/limiterMeter';
import { dbText, limiterMetrics } from '../../workstation/liveTelemetry';
import { liveTelemetry } from '../../workstation/telemetryAge';
import HelpBtn from './HelpBtn.vue';

const props = defineProps<{ ceiling: number; lookahead: number; isBypassed: boolean }>();

/** How far the bar goes: to the level, but not past the ceiling while the limiter holds it. */
function barWidth(peakDb: number | null): string {
  if (peakDb === null) return '0';
  const place = dbToMeterPct(peakDb);
  return `${(props.isBypassed ? place : Math.min(dbToMeterPct(props.ceiling), place)).toFixed(1)}%`;
}

const view = computed(() => {
  const telem = liveTelemetry.value;
  const reading = limiterMetrics(telem);
  // The limiter's own peak, else that of the output.
  const peakDb = numOrNull(reading?.[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP]) ?? telem?.output_peak_dbfs ?? null;
  const isAtCeiling = peakDb !== null && peakDb >= props.ceiling - LimiterUiConstants.LIMITING_MARGIN_DB;
  const isLimiting = !props.isBypassed && (Boolean(reading?.[LimiterUiConstants.TELEM_IS_LIMITING]) || isAtCeiling);
  const reductionDb = numOrNull(reading?.[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB]);
  return {
    isLimiting,
    badge: limiterGuardText({
      isBypassed: props.isBypassed, isMeasured: peakDb !== null, isLimiting,
      gainReductionDb: reductionDb === null ? Math.max(0, (peakDb ?? props.ceiling) - props.ceiling) : Math.abs(reductionDb),
    }),
    bar: barWidth(peakDb),
    level: peakDb !== null && peakDb <= LimiterUiConstants.METER_MIN_DB ? SILENCE_TEXT : dbText(peakDb, 'dB'),
  };
});
</script>

<template>
  <div class="ra-scream-guard-card">
    <div class="ra-normalizer-header">
      <span class="ra-normalizer-title">
        <span>Brickwall Peak &amp; Scream Guard</span>
        <HelpBtn help-key="lim_ceiling" />
      </span>
      <span id="scream-blocked-badge" class="ra-scream-blocked-badge" :class="{ 'is-active': view.isLimiting }">
        <span id="scream-blocked-icon">{{ view.isLimiting ? '🛡️' : '●' }}</span> <span id="scream-blocked-text">{{ view.badge }}</span>
      </span>
    </div>
    <div class="ra-level-row">
      <span>Your level</span>
      <div class="ra-scream-meter-lane">
        <div id="scream-live-bar" class="ra-scream-live-bar" :style="{ width: view.bar }"></div>
        <div id="scream-ceiling-marker" class="ra-scream-ceiling-marker" :style="{ left: `${dbToMeterPct(ceiling).toFixed(1)}%` }">
          <div class="ra-scream-ceiling-tag">{{ ceiling.toFixed(1) }} dBFS</div>
        </div>
      </div>
      <span class="ra-level-row__value">{{ view.level }}</span>
    </div>
    <div class="ra-normalizer-telemetry-row">
      <div class="ra-telem-pill ra-pill-target"><span>Scream Ceiling:</span><strong id="telem-lim-ceil">{{ ceiling.toFixed(1) }} dBFS</strong></div>
      <div class="ra-telem-pill ra-pill-whisper"><span>Lookahead:</span><strong id="telem-lim-la">{{ lookahead.toFixed(1) }} ms</strong></div>
    </div>
  </div>
</template>
