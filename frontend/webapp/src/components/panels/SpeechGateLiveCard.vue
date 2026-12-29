<script setup lang="ts">
import { computed } from 'vue';
import { clampNumber } from '../../../../shared/src/types/common';
import type { NodeBaseState, VoiceActivityState } from '../../types/pipeline';
import { numOrNull } from '../../workstation/apiValues';
import { isModelMissing } from '../../workstation/speechGateModelStore';
import { bridge } from '../../workstation/wsState';
import { levelPercent, nodeCustomMetrics } from '../../workstation/liveTelemetry';

// Live readout of the SpeechGateNode telemetry (SpeechGateTelemetryKeys): probability meter with
// open/close markers, FSM state pill, backend, decision latency and fault / model-missing banners.
const props = defineProps<{ s: NodeBaseState }>();
/** A probability as a place on the bar. */
const pct = (p: number): number => clampNumber(p * 100, 0, 100);
const onPct = computed(() => pct(Number(props.s.onThresh ?? 0.5)).toFixed(1));
const offPct = computed(() => pct(Number(props.s.offThresh ?? 0.35)).toFixed(1));
// Input level meter spans -80 .. 0 dBFS (levelPercent); the hysteresis mirrors SpeechGateConstants.LEVEL_HYSTERESIS_DB.
const LEVEL_HYSTERESIS_DB = 6;
const minLevel = computed(() => Number(props.s.minLevelDb ?? -50));
const levelOn = computed(() => minLevel.value > -80);

const live = computed(() => {
  const m = nodeCustomMetrics(bridge.latestTelemetry, 'speech_gate');
  if (!m) return null;
  return {
    prob: numOrNull(m.speech_probability) ?? 0,
    active: Boolean(m.speech_active),
    state: (typeof m.vad_state === 'string' ? m.vad_state : 'SILENT') as VoiceActivityState,
    backend: typeof m.vad_backend === 'string' ? m.vad_backend : '',
    latencyMs: numOrNull(m.vad_decision_latency_ms),
    inferUs: numOrNull(m.vad_inference_us),
    fault: Boolean(m.vad_fault),
    modelLoaded: m.model_loaded !== false,
    warmup: numOrNull(m.warmup_remaining) ?? 0,
    clipRisk: Boolean(m.onset_clip_risk),
    levelDb: numOrNull(m.input_level_dbfs),
    levelOpen: typeof m.level_gate_open === 'boolean' ? m.level_gate_open : null,
  };
});

const stateClasses = computed(() => {
  const l = live.value;
  if (!l) return {};
  return {
    'is-open': !l.fault && l.state === 'ACTIVE',
    'is-hold': !l.fault && l.state === 'ONSET_DEBOUNCE',
    'is-release': !l.fault && l.state === 'HANGOVER',
    'is-closed': l.fault || l.state === 'SILENT',
  };
});

const pillText = computed(() => {
  const l = live.value;
  if (!l) return 'IDLE';
  if (l.fault) return 'FAULT';
  if (l.warmup > 0) return 'WARM-UP';
  return l.state === 'ONSET_DEBOUNCE' ? 'ONSET' : l.state;
});
/** Another detector stands in for the chosen one. */
const isFallback = computed(() => Boolean(live.value && !live.value.modelLoaded && props.s.backend !== 'heuristic'));
</script>

<template>
  <div class="ra-live-card ra-live-card--gate">
    <div class="ra-live-card__head ra-live-card__head--gate">
      <span>Live Speech Probability</span>
      <span id="sgate-live-prob" class="ra-live-value">{{ live ? `p = ${live.prob.toFixed(2)}` : 'p = --' }}</span>
      <span id="sgate-live-backend" class="ra-live-value">{{ live && live.backend ? live.backend : '--' }}</span>
      <span id="sgate-live-state" class="ra-gate-state-pill" :class="stateClasses">{{ pillText }}</span>
    </div>
    <div class="ra-gate-live-track">
      <div id="sgate-live-bar" class="ra-gate-live-fill" :style="live ? { width: `${pct(live.prob).toFixed(1)}%` } : undefined"></div>
      <div class="ra-gate-close-marker" :style="{ left: `${offPct}%` }" title="Close Threshold (probability)"></div>
      <div class="ra-gate-thresh-marker" :style="{ left: `${onPct}%` }" title="Open Threshold (probability)"></div>
    </div>
    <div class="ra-live-card__head ra-live-card__head--gate ra-live-card__head--next">
      <span>Live Input Level</span>
      <span id="sgate-live-level" class="ra-live-value">{{ live && live.levelDb !== null ? `${live.levelDb.toFixed(1)} dBFS` : '-- dBFS' }}</span>
      <span class="ra-live-value">{{ levelOn ? `min ${Math.round(minLevel)} dBFS` : 'level check off' }}</span>
      <span id="sgate-live-level-state" class="ra-gate-state-pill" :class="live && levelOn && live.levelOpen !== null ? (live.levelOpen ? 'is-open' : 'is-closed') : {}">
        {{ !live || live.levelOpen === null ? 'NO DATA' : !levelOn ? 'OFF' : live.levelOpen ? 'LOUD ENOUGH' : 'TOO QUIET' }}
      </span>
    </div>
    <div class="ra-gate-live-track">
      <div id="sgate-live-level-bar" class="ra-gate-live-fill" :style="live && live.levelDb !== null ? { width: `${levelPercent(live.levelDb).toFixed(1)}%` } : undefined"></div>
      <template v-if="levelOn">
        <div class="ra-gate-close-marker" :style="{ left: `${levelPercent(minLevel - LEVEL_HYSTERESIS_DB).toFixed(1)}%` }" title="Stays open down to this level"></div>
        <div class="ra-gate-thresh-marker" :style="{ left: `${levelPercent(minLevel).toFixed(1)}%` }" title="Minimum Voice Level (opens above)"></div>
      </template>
    </div>
    <div class="ra-gate-live-foot">
      <span>Decision latency: <strong id="sgate-live-latency">{{ live && live.latencyMs !== null ? `${live.latencyMs.toFixed(1)} ms` : '-- ms' }}</strong></span>
      <span v-if="isFallback && isModelMissing" class="ra-text-warn">No model installed: “{{ live?.backend }}” is in use</span>
      <span>Inference: <strong id="sgate-live-infer">{{ live && live.inferUs !== null ? `${Math.round(live.inferUs)} µs` : '-- µs' }}</strong></span>
    </div>
    <div v-if="live && live.fault" class="ra-aec-loop-warning">
      <span>Speech detector fault: the gate follows its fail policy ({{ s.failPolicy === 'fail_closed' ? 'muted' : 'passing audio' }}). Reset by toggling bypass or restarting audio.</span>
    </div>
    <div v-else-if="live && isFallback && !isModelMissing" class="ra-aec-loop-warning">
      <span>The chosen detector’s model is not loaded, so “{{ live.backend }}” is in use.</span>
    </div>
    <div v-else-if="live && live.clipRisk" class="ra-aec-loop-warning">
      <span>Detector decides later than the lookahead: word onsets may be clipped. Increase Lookahead.</span>
    </div>
  </div>
</template>
