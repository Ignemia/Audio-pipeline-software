<script setup lang="ts">
// The live level display of the limiter's Basic view; empty while nothing is measured.
import { computed } from 'vue';
import { LimiterUiConstants } from '../../constants/limiterUiConstants';
import { SILENCE_TEXT } from '../../constants/levelMeterUiConstants';
import { limiterGuardText } from '../../workstation/limiterGuardText';
import { dbToMeterPct } from '../../workstation/limiterMeter';
import { dbText } from '../../workstation/liveTelemetry';
import { limiterReading } from '../../workstation/nodeReadings';
import { liveTelemetry } from '../../workstation/telemetryAge';
import RaHelpBtn from './RaHelpBtn.vue';

const props = defineProps<{ ceiling: number; lookahead: number; isBypassed: boolean }>();

/** How far the bar goes: to the level, but not past the ceiling while the limiter holds it. */
function barWidth(peakDb: number | null): string {
  if (peakDb === null) return '0';
  const place = dbToMeterPct(peakDb);
  return `${(props.isBypassed ? place : Math.min(dbToMeterPct(props.ceiling), place)).toFixed(1)}%`;
}

const view = computed(() => {
  const telem = liveTelemetry.value;
  const reading = limiterReading(telem);
  // The limiter's own peak, else that of the output.
  const peakDb = reading?.outputTruePeakDbtp ?? telem?.output_peak_dbfs ?? null;
  const isAtCeiling = peakDb !== null && peakDb >= props.ceiling - LimiterUiConstants.LIMITING_MARGIN_DB;
  const isLimiting = !props.isBypassed && (reading?.isLimiting || isAtCeiling);
  const reductionDb = reading?.gainReductionDb ?? null;
  return {
    isLimiting,
    isBelow: !props.isBypassed && peakDb !== null && !isLimiting,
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
  <div class="ra-scream-guard">
    <div class="ra-loudness__header">
      <span class="ra-loudness__title">
        <span>Brickwall Peak &amp; Scream Guard</span>
        <RaHelpBtn help-key="lim_ceiling" />
      </span>
      <span id="ra-scream-blocked-badge" class="ra-scream-guard__blocked" :class="{ 'is-active': view.isLimiting, 'is-ok': view.isBelow }">
        <span id="ra-scream-blocked-icon">{{ view.isLimiting ? '🛡️' : '●' }}</span> <span id="ra-scream-blocked-text">{{ view.badge }}</span>
      </span>
    </div>
    <div class="ra-level-row">
      <span>Your level</span>
      <div class="ra-scream-guard__lane">
        <div id="ra-scream-live-bar" class="ra-scream-guard__bar" :style="{ width: view.bar }"></div>
        <div id="ra-scream-ceiling-marker" class="ra-scream-guard__ceiling" :style="{ left: `${dbToMeterPct(ceiling).toFixed(1)}%` }">
          <div class="ra-scream-guard__ceiling-tag">{{ ceiling.toFixed(1) }} dBFS</div>
        </div>
      </div>
      <span class="ra-level-row__value">{{ view.level }}</span>
    </div>
    <div class="ra-loudness__values">
      <div class="ra-loudness__value ra-loudness__value--target"><span>Scream Ceiling:</span><strong id="ra-telem-lim-ceil">{{ ceiling.toFixed(1) }} dBFS</strong></div>
      <div class="ra-loudness__value ra-loudness__value--whisper"><span>Look-ahead:</span><strong id="ra-telem-lim-la">{{ lookahead.toFixed(1) }} ms</strong></div>
    </div>
  </div>
</template>
