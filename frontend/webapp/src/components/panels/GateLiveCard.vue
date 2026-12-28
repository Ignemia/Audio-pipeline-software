<script setup lang="ts">
import { computed } from 'vue';
import { GateUiConstants } from '../../constants/dspUiConstants';
import type { NodeBaseState } from '../../types/pipeline';
import { numOrNull } from '../../workstation/apiValues';
import { bridge } from '../../workstation/wsState';
import { calibrateGateRoomFloor } from '../../workstation/wsSync';

const props = defineProps<{ s: NodeBaseState; adv: boolean }>();
const pct = (db: number): number => Math.max(2, Math.min(98, ((db + 80) / 80) * 100));

const openDb = computed(() => Number(props.s.thresh ?? -48.0));
const closeEffDb = computed(() =>
  props.adv ? Math.min(openDb.value, Number(props.s.closeThresh ?? -54.0)) : Math.max(GateUiConstants.MIN_THRESH_DB, openDb.value - GateUiConstants.BASIC_HYSTERESIS_DB)
);
const threshPct = computed(() => pct(openDb.value).toFixed(1));
const closePct = computed(() => pct(closeEffDb.value).toFixed(1));

// Updates the gate readings from the telemetry poll.
const live = computed(() => {
  const t = bridge.latestTelemetry;
  if (!t) return null;
  const metrics = (t.node_metrics as Record<string, Record<string, unknown>>) || {};
  const custom = ((metrics.gate || {}).custom_metrics as Record<string, unknown>) || {};
  const envDb = numOrNull(custom.input_env_dbfs) ?? numOrNull(t.input_rms_dbfs) ?? -80.0;
  const state = typeof custom.gate_state === 'string'
    ? custom.gate_state.toUpperCase()
    : envDb >= Number(props.s.thresh || -48.0) ? 'OPEN' : 'CLOSED';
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

const stateClasses = computed(() => {
  const l = live.value;
  if (!l) return {};
  return {
    'is-open': !l.calibrating && (l.state === 'OPEN' || l.state === 'ATTACK'),
    'is-hold': l.calibrating || l.state === 'HOLD',
    'is-release': !l.calibrating && l.state === 'RELEASE',
    'is-closed': !l.calibrating && l.state === 'CLOSED',
  };
});
</script>

<template>
  <div class="ra-live-card ra-live-card--gate">
    <div class="ra-live-card__head ra-live-card__head--gate">
      <span>Live Gate Input Envelope</span>
      <span id="gate-live-db" class="ra-live-value">{{ live ? `${live.envDb.toFixed(1)} dBFS` : '-- dBFS' }}</span>
      <span id="gate-live-gr" class="ra-live-value">{{ live && live.grDb !== null ? `GR: ${live.grDb.toFixed(1)} dB` : 'GR: -- dB' }}</span>
      <span id="gate-live-state-badge" class="ra-gate-state-pill" :class="stateClasses">{{ live ? (live.calibrating ? 'CALIBRATING' : live.state) : 'IDLE' }}</span>
    </div>
    <div class="ra-gate-live-track">
      <div id="gate-live-bar" class="ra-gate-live-fill" :style="live ? { width: `${Math.max(0, Math.min(100, ((live.envDb + 80) / 80) * 100)).toFixed(1)}%` } : undefined"></div>
      <div id="gate-live-floor-marker" class="ra-gate-floor-marker" :style="{ left: live && live.floorDb !== null ? `${pct(live.floorDb).toFixed(1)}%` : '18.8%' }" title="Estimated Room Noise Floor"></div>
      <div id="gate-live-eff-close-marker" class="ra-gate-eff-marker is-close" :style="{ left: live && live.effClose !== null ? `${pct(live.effClose).toFixed(1)}%` : `${closePct}%` }" title="Effective Guarded Close Threshold"></div>
      <div id="gate-live-eff-open-marker" class="ra-gate-eff-marker" :style="{ left: live && live.effOpen !== null ? `${pct(live.effOpen).toFixed(1)}%` : `${threshPct}%` }" title="Effective Guarded Open Threshold"></div>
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
