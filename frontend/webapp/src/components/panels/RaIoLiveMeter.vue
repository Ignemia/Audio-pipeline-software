<script setup lang="ts">
// Live level meter of the input and output nodes.
import { computed } from 'vue';
import { IoUiConstants } from '../../constants/ioUiConstants';
import { ioMeterView } from '../../workstation/ioMeterView';
import { levelSentence } from '../../workstation/liveSentences';
import type { LevelSide } from '../../workstation/liveTelemetry';
import { liveTelemetry } from '../../workstation/telemetryAge';

const props = defineProps<{ nodeId: LevelSide; adv: boolean; isDcBlocked?: boolean }>();
const isOut = computed(() => props.nodeId === 'output');
const view = computed(() => ioMeterView(liveTelemetry.value, props.nodeId));
</script>

<template>
  <div class="ra-live-card">
    <div v-if="!adv" class="ra-live-card__head"><span id="ra-io-live-sentence">{{ levelSentence(liveTelemetry, nodeId) }}</span></div>
    <div v-else class="ra-live-card__head">
      <span>{{ isOut ? 'Virtual Output Level & Safety Meter' : 'Mic Input Level & Conditioning Meter' }}</span>
      <div class="ra-io-meter__metrics">
        <span>Peak: <strong id="ra-io-live-peak">{{ view.peak }}</strong></span>
        <span>RMS: <strong id="ra-io-live-rms">{{ view.rms }}</strong></span>
      </div>
      <span id="ra-io-live-status-led" class="ra-led" :class="view.ledClass">{{ view.led }}</span>
    </div>
    <div class="ra-io-meter__track">
      <div id="ra-io-live-bar" class="ra-io-meter__fill" :style="view.width ? { width: view.width } : undefined"></div>
    </div>
    <div v-if="adv" class="ra-io-meter__foot">
      <template v-if="isOut">
        <span>Headroom: <strong id="ra-io-live-headroom">{{ view.headroom }}</strong></span><span>Hardware Guard: [-1.0, +1.0]</span>
      </template>
      <template v-else>
        <span>DC Offset Est: <strong id="ra-io-live-dc">{{ view.dc }}</strong></span><span>{{ isDcBlocked ? `${IoUiConstants.DC_CUTOFF_HZ} Hz High-Pass Conditioning` : 'DC blocker is off' }}</span>
      </template>
    </div>
  </div>
</template>
