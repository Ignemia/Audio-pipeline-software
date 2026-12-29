<script setup lang="ts">
import { computed } from 'vue';
import { GATE_STATE_LOOKS } from '../../constants/gateStates';
import { GateUiConstants } from '../../constants/gateUiConstants';
import type { NodeBaseState } from '../../types/pipeline';
import { gateSentence } from '../../workstation/liveSentences';
import { levelPercent } from '../../workstation/liveTelemetry';
import { gateReading } from '../../workstation/nodeReadings';
import { settingsOf } from '../../workstation/nodeSettings';
import { liveTelemetry } from '../../workstation/telemetryAge';
import RaHelpBtn from './RaHelpBtn.vue';
import { calibrateGateRoomFloor, calibration } from '../../workstation/gateCalibration';

const props = defineProps<{ nodeState: NodeBaseState; adv: boolean }>();
const settings = computed(() => settingsOf('gate', props.nodeState));

const openDb = computed(() => settings.value.thresh);
// The gate uses the stored close threshold in Basic as well as in Advanced.
const closeEffDb = computed(() => Math.min(openDb.value, settings.value.closeThresh));
const threshPct = computed(() => levelPercent(openDb.value).toFixed(1));
const closePct = computed(() => levelPercent(closeEffDb.value).toFixed(1));

// Updates the gate readings from the telemetry poll.
const live = computed(() => gateReading(liveTelemetry.value));

const stateClass = computed(() => {
  const reading = live.value;
  if (!reading) return '';
  // Calibrating looks like holding.
  return reading.isCalibrating ? GATE_STATE_LOOKS.HOLD.liveClass : GATE_STATE_LOOKS[reading.state].liveClass;
});

/** A level as a place on the track, in percent. */
const placeOf = (db: number): string => `${levelPercent(db).toFixed(1)}%`;
/** Where the bar and the measured markers stand; an effective threshold without a reading keeps its nominal place. */
const places = computed(() => {
  const reading = live.value;
  const floorDb = reading?.ambientFloorDbfs ?? null;
  const effClose = reading?.effectiveCloseThreshDb ?? null;
  const effOpen = reading?.effectiveOpenThreshDb ?? null;
  return {
    bar: reading ? { width: placeOf(reading.inputEnvDbfs) } : undefined,
    floor: floorDb === null ? null : placeOf(floorDb),
    effectiveClose: effClose === null ? `${closePct.value}%` : placeOf(effClose),
    effectiveOpen: effOpen === null ? `${threshPct.value}%` : placeOf(effOpen),
  };
});

/** The words of the state pill. */
const stateText = computed(() => {
  const reading = live.value;
  if (!reading) return 'IDLE';
  return reading.isCalibrating ? 'CALIBRATING' : reading.state;
});
</script>

<template>
  <div class="ra-live-card ra-live-card--gate">
    <div class="ra-live-card__head ra-live-card__head--gate">
      <span>{{ adv ? 'Live Gate Input Envelope' : gateSentence(liveTelemetry) }}</span>
      <span v-if="adv" id="ra-gate-live-db" class="ra-live-card__pill">{{ live ? `${live.inputEnvDbfs.toFixed(1)} dBFS` : '-- dBFS' }}</span>
      <span v-if="adv" id="ra-gate-live-gr" class="ra-live-card__pill">{{ live && live.gainReductionDb !== null ? `GR: ${live.gainReductionDb.toFixed(1)} dB` : 'GR: -- dB' }}</span>
      <span v-if="adv" id="ra-gate-live-state-badge" class="ra-gate-meter__state" :class="stateClass">{{ stateText }}</span>
    </div>
    <div class="ra-gate-meter__track">
      <div id="ra-gate-live-bar" class="ra-gate-meter__fill" :style="places.bar"></div>
      <div
        v-if="adv && places.floor !== null"
        id="ra-gate-live-floor-marker"
        class="ra-gate-meter__floor"
        :style="{ left: places.floor }"
        title="Estimated Room Noise Floor"
      ></div>
      <div
        v-if="adv"
        id="ra-gate-live-eff-close-marker"
        class="ra-gate-meter__effective is-close"
        :style="{ left: places.effectiveClose }"
        title="Effective Guarded Close Threshold"
      ></div>
      <div
        v-if="adv"
        id="ra-gate-live-eff-open-marker"
        class="ra-gate-meter__effective"
        :style="{ left: places.effectiveOpen }"
        title="Effective Guarded Open Threshold"
      ></div>
      <div id="ra-gate-live-close-marker" class="ra-gate-meter__close" :style="{ left: `${closePct}%` }" :title="adv ? 'Nominal Close Threshold' : 'The gate closes below this level'"></div>
      <div id="ra-gate-live-thresh-marker" class="ra-gate-meter__threshold" :style="{ left: `${threshPct}%` }" :title="adv ? 'Nominal Open Threshold' : 'The gate opens above this level'"></div>
    </div>
    <div class="ra-gate-meter__foot">
      <span v-if="adv">Ambient Room Floor: <strong id="ra-gate-live-floor-db">{{ live && live.ambientFloorDbfs !== null ? `${live.ambientFloorDbfs.toFixed(1)} dBFS` : '-- dBFS' }}</strong></span>
      <span class="ra-param-card__name">
        <button id="ra-btn-gate-calibrate" type="button" class="ra-gate-meter__calibrate" :disabled="calibration.calibrating" @click="calibrateGateRoomFloor()">
          {{ calibration.calibrating ? 'Stay silent…' : `Measure room noise (stay silent for ${GateUiConstants.CALIBRATION_SEC} s)` }}
        </button>
        <RaHelpBtn help-key="gate_room" />
      </span>
    </div>
  </div>
</template>
