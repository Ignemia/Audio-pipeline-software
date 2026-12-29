<script setup lang="ts">
import { computed } from 'vue';
import { GATE_STATE_LOOKS } from '../../constants/gateStates';
import { GATE_TELEMETRY } from '../../constants/telemetryKeys';
import type { GateState, NodeBaseState } from '../../types/pipeline';
import { numOrNull } from '../../workstation/apiValues';
import { gateSentence } from '../../workstation/liveSentences';
import { gateMetrics, levelPercent } from '../../workstation/liveTelemetry';
import { settingsOf } from '../../workstation/nodeSettings';
import { liveTelemetry } from '../../workstation/telemetryAge';
import HelpBtn from './HelpBtn.vue';
import { calibrateGateRoomFloor, calibration } from '../../workstation/gateCalibration';

const props = defineProps<{ nodeState: NodeBaseState; adv: boolean }>();
const settings = computed(() => settingsOf('gate', props.nodeState));

const openDb = computed(() => settings.value.thresh);
// The gate uses the stored close threshold in Basic as well as in Advanced.
const closeEffDb = computed(() => Math.min(openDb.value, settings.value.closeThresh));
const threshPct = computed(() => levelPercent(openDb.value).toFixed(1));
const closePct = computed(() => levelPercent(closeEffDb.value).toFixed(1));

// Updates the gate readings from the telemetry poll.
const live = computed(() => {
  const custom = gateMetrics(liveTelemetry.value);
  if (!custom) return null;
  return {
    envDb: custom[GATE_TELEMETRY.inputEnvDbfs],
    grDb: numOrNull(custom[GATE_TELEMETRY.gainReductionDb]),
    state: custom[GATE_TELEMETRY.state].toUpperCase(),
    floorDb: numOrNull(custom[GATE_TELEMETRY.ambientFloorDbfs]),
    effOpen: numOrNull(custom[GATE_TELEMETRY.effectiveOpenThreshDb]),
    effClose: numOrNull(custom[GATE_TELEMETRY.effectiveCloseThreshDb]),
    calibrating: Boolean(custom[GATE_TELEMETRY.isCalibrating]),
  };
});

const stateClass = computed(() => {
  const reading = live.value;
  if (!reading) return '';
  // Calibrating looks like holding.
  return reading.calibrating ? GATE_STATE_LOOKS.HOLD.liveClass : GATE_STATE_LOOKS[reading.state as GateState]?.liveClass;
});

/** A level as a place on the track, in percent. */
const placeOf = (db: number): string => `${levelPercent(db).toFixed(1)}%`;
/** Where the bar and the measured markers stand; an effective threshold without a reading keeps its nominal place. */
const places = computed(() => {
  const reading = live.value;
  const floorDb = reading?.floorDb ?? null;
  const effClose = reading?.effClose ?? null;
  const effOpen = reading?.effOpen ?? null;
  return {
    bar: reading ? { width: placeOf(reading.envDb) } : undefined,
    floor: floorDb === null ? null : placeOf(floorDb),
    effectiveClose: effClose === null ? `${closePct.value}%` : placeOf(effClose),
    effectiveOpen: effOpen === null ? `${threshPct.value}%` : placeOf(effOpen),
  };
});

/** The words of the state pill. */
const stateText = computed(() => {
  const reading = live.value;
  if (!reading) return 'IDLE';
  return reading.calibrating ? 'CALIBRATING' : reading.state;
});
</script>

<template>
  <div class="ra-live-card ra-live-card--gate">
    <div class="ra-live-card__head ra-live-card__head--gate">
      <span>{{ adv ? 'Live Gate Input Envelope' : gateSentence(liveTelemetry) }}</span>
      <span v-if="adv" id="gate-live-db" class="ra-live-value">{{ live ? `${live.envDb.toFixed(1)} dBFS` : '-- dBFS' }}</span>
      <span v-if="adv" id="gate-live-gr" class="ra-live-value">{{ live && live.grDb !== null ? `GR: ${live.grDb.toFixed(1)} dB` : 'GR: -- dB' }}</span>
      <span v-if="adv" id="gate-live-state-badge" class="ra-gate-state-pill" :class="stateClass">{{ stateText }}</span>
    </div>
    <div class="ra-gate-live-track">
      <div id="gate-live-bar" class="ra-gate-live-fill" :style="places.bar"></div>
      <div
        v-if="adv && places.floor !== null"
        id="gate-live-floor-marker"
        class="ra-gate-floor-marker"
        :style="{ left: places.floor }"
        title="Estimated Room Noise Floor"
      ></div>
      <div
        v-if="adv"
        id="gate-live-eff-close-marker"
        class="ra-gate-eff-marker is-close"
        :style="{ left: places.effectiveClose }"
        title="Effective Guarded Close Threshold"
      ></div>
      <div
        v-if="adv"
        id="gate-live-eff-open-marker"
        class="ra-gate-eff-marker"
        :style="{ left: places.effectiveOpen }"
        title="Effective Guarded Open Threshold"
      ></div>
      <div id="gate-live-close-marker" class="ra-gate-close-marker" :style="{ left: `${closePct}%` }" :title="adv ? 'Nominal Close Threshold' : 'The gate closes below this level'"></div>
      <div id="gate-live-thresh-marker" class="ra-gate-thresh-marker" :style="{ left: `${threshPct}%` }" :title="adv ? 'Nominal Open Threshold' : 'The gate opens above this level'"></div>
    </div>
    <div class="ra-gate-live-foot">
      <span v-if="adv">Ambient Room Floor: <strong id="gate-live-floor-db">{{ live && live.floorDb !== null ? `${live.floorDb.toFixed(1)} dBFS` : '-- dBFS' }}</strong></span>
      <span class="ra-param-name-wrap">
        <button id="btn-gate-calibrate" type="button" class="ra-btn-gate-calibrate" :disabled="calibration.calibrating" @click="calibrateGateRoomFloor()">
          {{ calibration.calibrating ? 'Stay silent…' : 'Measure room noise (stay silent for 1.5 s)' }}
        </button>
        <HelpBtn help-key="gate_room" />
      </span>
    </div>
  </div>
</template>
