<script setup lang="ts">
import { computed } from 'vue';
import { GateUiConstants } from '../../constants/dspUiConstants';
import { GATE_STATE_LOOKS } from '../../constants/gateStates';
import type { GateState, NodeBaseState } from '../../types/pipeline';
import { numOrNull } from '../../workstation/apiValues';
import { levelPercent, nodeCustomMetrics } from '../../workstation/liveTelemetry';
import { bridge } from '../../workstation/wsState';
import { calibrateGateRoomFloor } from '../../workstation/wsSync';

const props = defineProps<{ nodeState: NodeBaseState; adv: boolean }>();

const openDb = computed(() => Number(props.nodeState.thresh ?? -48.0));
const closeEffDb = computed(() =>
  props.adv ? Math.min(openDb.value, Number(props.nodeState.closeThresh ?? -54.0)) : Math.max(GateUiConstants.MIN_THRESH_DB, openDb.value - GateUiConstants.BASIC_HYSTERESIS_DB)
);
const threshPct = computed(() => levelPercent(openDb.value).toFixed(1));
const closePct = computed(() => levelPercent(closeEffDb.value).toFixed(1));

/** The gate's own state; without one it is guessed from the level and the threshold. */
function gateState(reported: unknown, envDb: number): string {
  if (typeof reported === 'string') return reported.toUpperCase();
  return envDb >= Number(props.nodeState.thresh || -48.0) ? 'OPEN' : 'CLOSED';
}

// Updates the gate readings from the telemetry poll.
const live = computed(() => {
  const telem = bridge.latestTelemetry;
  if (!telem) return null;
  const custom = nodeCustomMetrics(telem, 'gate') ?? {};
  const envDb = numOrNull(custom.input_env_dbfs) ?? numOrNull(telem.input_rms_dbfs) ?? -80.0;
  const state = gateState(custom.gate_state, envDb);
  return {
    envDb,
    grDb: numOrNull(custom.gain_reduction_db),
    state,
    floorDb: numOrNull(custom.ambient_floor_dbfs),
    effOpen: numOrNull(custom.effective_open_thresh_db),
    effClose: numOrNull(custom.effective_close_thresh_db),
    calibrating: Boolean(custom.is_calibrating),
  };
});

const stateClass = computed(() => {
  const reading = live.value;
  if (!reading) return '';
  // Calibrating looks like holding.
  return reading.calibrating ? GATE_STATE_LOOKS.HOLD.liveClass : GATE_STATE_LOOKS[reading.state as GateState]?.liveClass;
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
      <span>Live Gate Input Envelope</span>
      <span id="gate-live-db" class="ra-live-value">{{ live ? `${live.envDb.toFixed(1)} dBFS` : '-- dBFS' }}</span>
      <span id="gate-live-gr" class="ra-live-value">{{ live && live.grDb !== null ? `GR: ${live.grDb.toFixed(1)} dB` : 'GR: -- dB' }}</span>
      <span id="gate-live-state-badge" class="ra-gate-state-pill" :class="stateClass">{{ stateText }}</span>
    </div>
    <div class="ra-gate-live-track">
      <div id="gate-live-bar" class="ra-gate-live-fill" :style="live ? { width: `${levelPercent(live.envDb).toFixed(1)}%` } : undefined"></div>
      <div id="gate-live-floor-marker" class="ra-gate-floor-marker" :style="{ left: live && live.floorDb !== null ? `${levelPercent(live.floorDb).toFixed(1)}%` : '18.8%' }" title="Estimated Room Noise Floor"></div>
      <div id="gate-live-eff-close-marker" class="ra-gate-eff-marker is-close" :style="{ left: live && live.effClose !== null ? `${levelPercent(live.effClose).toFixed(1)}%` : `${closePct}%` }" title="Effective Guarded Close Threshold"></div>
      <div id="gate-live-eff-open-marker" class="ra-gate-eff-marker" :style="{ left: live && live.effOpen !== null ? `${levelPercent(live.effOpen).toFixed(1)}%` : `${threshPct}%` }" title="Effective Guarded Open Threshold"></div>
      <div id="gate-live-close-marker" class="ra-gate-close-marker" :style="{ left: `${closePct}%` }" title="Nominal Close Threshold"></div>
      <div id="gate-live-thresh-marker" class="ra-gate-thresh-marker" :style="{ left: `${threshPct}%` }" title="Nominal Open Threshold"></div>
    </div>
    <div class="ra-gate-live-foot">
      <span>Ambient Room Floor: <strong id="gate-live-floor-db">{{ live && live.floorDb !== null ? `${live.floorDb.toFixed(1)} dBFS` : '-- dBFS' }}</strong></span>
      <button id="btn-gate-calibrate" type="button" class="ra-btn-gate-calibrate" :disabled="bridge.calibrating" @click="calibrateGateRoomFloor()">
        {{ bridge.calibrating ? 'Calibrating room (1.5s)...' : 'Calibrate Room Floor (1.5s)' }}
      </button>
    </div>
  </div>
</template>
