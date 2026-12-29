<script setup lang="ts">
import { computed } from 'vue';
import { clampNumber } from '../../../../shared/src/types/common';
import { SPEECH_GATE_TELEMETRY } from '../../constants/telemetryKeys';
import type { NodeBaseState, VoiceActivityState } from '../../types/pipeline';
import { numOrNull } from '../../workstation/apiValues';
import { detectorName } from '../../workstation/cardValueTexts';
import { settingsOf } from '../../workstation/nodeSettings';
import { isModelMissing } from '../../workstation/speechGateModelStore';
import { liveTelemetry } from '../../workstation/telemetryAge';
import { speechGateSentence } from '../../workstation/liveSentences';
import { levelPercent, nodeCustomMetrics } from '../../workstation/liveTelemetry';

// Live readout of the SpeechGateNode telemetry (SpeechGateTelemetryKeys): probability meter with
// open/close markers, FSM state pill, backend, decision latency and fault / model-missing banners.
const props = defineProps<{ nodeState: NodeBaseState; adv: boolean }>();
const settings = computed(() => settingsOf('speech_gate', props.nodeState));
/** A probability as a place on the bar. */
const probabilityPercent = (p: number): number => clampNumber(p * 100, 0, 100);
const onPct = computed(() => probabilityPercent(settings.value.onThresh).toFixed(1));
const offPct = computed(() => probabilityPercent(settings.value.offThresh).toFixed(1));
// Input level meter spans -80 .. 0 dBFS (levelPercent); the hysteresis mirrors SpeechGateConstants.LEVEL_HYSTERESIS_DB.
const LEVEL_HYSTERESIS_DB = 6;
const minLevel = computed(() => settings.value.minLevelDb);
const levelOn = computed(() => minLevel.value > -80);

const live = computed(() => {
  const metrics = nodeCustomMetrics(liveTelemetry.value, 'speech_gate');
  if (!metrics) return null;
  const state = metrics[SPEECH_GATE_TELEMETRY.state];
  const backend = metrics[SPEECH_GATE_TELEMETRY.backend];
  const levelOpen = metrics[SPEECH_GATE_TELEMETRY.isLevelGateOpen];
  return {
    prob: numOrNull(metrics[SPEECH_GATE_TELEMETRY.probability]) ?? 0,
    active: Boolean(metrics[SPEECH_GATE_TELEMETRY.isActive]),
    state: (typeof state === 'string' ? state : 'SILENT') as VoiceActivityState,
    backend: typeof backend === 'string' ? detectorName(backend) : '',
    latencyMs: numOrNull(metrics[SPEECH_GATE_TELEMETRY.decisionLatencyMs]),
    inferUs: numOrNull(metrics[SPEECH_GATE_TELEMETRY.inferenceUs]),
    fault: Boolean(metrics[SPEECH_GATE_TELEMETRY.hasFault]),
    modelLoaded: metrics[SPEECH_GATE_TELEMETRY.isModelLoaded] !== false,
    warmup: numOrNull(metrics[SPEECH_GATE_TELEMETRY.warmupRemaining]) ?? 0,
    clipRisk: Boolean(metrics[SPEECH_GATE_TELEMETRY.isOnsetAtRisk]),
    levelDb: numOrNull(metrics[SPEECH_GATE_TELEMETRY.inputLevelDbfs]),
    levelOpen: typeof levelOpen === 'boolean' ? levelOpen : null,
  };
});

const stateClasses = computed(() => {
  const reading = live.value;
  if (!reading) return {};
  return {
    'is-open': !reading.fault && reading.state === 'ACTIVE',
    'is-hold': !reading.fault && reading.state === 'ONSET_DEBOUNCE',
    'is-release': !reading.fault && reading.state === 'HANGOVER',
    'is-closed': reading.fault || reading.state === 'SILENT',
  };
});

const pillText = computed(() => {
  const reading = live.value;
  if (!reading) return 'IDLE';
  if (reading.fault) return 'FAULT';
  if (reading.warmup > 0) return 'WARM-UP';
  return reading.state === 'ONSET_DEBOUNCE' ? 'ONSET' : reading.state;
});
/** The pill of the level check: its words and its colour. */
const levelState = computed((): { text: string; cls: string } => {
  const reading = live.value;
  if (!reading || reading.levelOpen === null) return { text: 'NO DATA', cls: '' };
  if (!levelOn.value) return { text: 'OFF', cls: '' };
  return reading.levelOpen ? { text: 'LOUD ENOUGH', cls: 'is-open' } : { text: 'TOO QUIET', cls: 'is-closed' };
});
/** Another detector stands in for the chosen one. */
const isFallback = computed(() => Boolean(live.value && !live.value.modelLoaded && settings.value.backend !== 'heuristic'));
</script>

<template>
  <div class="ra-live-card ra-live-card--gate">
    <div class="ra-live-card__head ra-live-card__head--gate">
      <span>{{ adv ? 'Live Speech Probability' : speechGateSentence(liveTelemetry) }}</span>
      <span v-if="adv" id="sgate-live-prob" class="ra-live-value">{{ live ? `p = ${live.prob.toFixed(2)}` : 'p = --' }}</span>
      <span v-if="adv" id="sgate-live-backend" class="ra-live-value">{{ live && live.backend ? live.backend : '--' }}</span>
      <span v-if="adv" id="sgate-live-state" class="ra-gate-state-pill" :class="stateClasses">{{ pillText }}</span>
    </div>
    <div class="ra-gate-live-track">
      <div id="sgate-live-bar" class="ra-gate-live-fill" :style="live ? { width: `${probabilityPercent(live.prob).toFixed(1)}%` } : undefined"></div>
      <div class="ra-gate-close-marker" :style="{ left: `${offPct}%` }" :title="adv ? 'Close Threshold (probability)' : 'Below this it is no longer speech'"></div>
      <div class="ra-gate-thresh-marker" :style="{ left: `${onPct}%` }" :title="adv ? 'Open Threshold (probability)' : 'Above this it counts as speech'"></div>
    </div>
    <div class="ra-live-card__head ra-live-card__head--gate ra-live-card__head--next">
      <span>{{ adv ? 'Live Input Level' : 'Your level' }}</span>
      <span v-if="adv" id="sgate-live-level" class="ra-live-value">{{ live && live.levelDb !== null ? `${live.levelDb.toFixed(1)} dBFS` : '-- dBFS' }}</span>
      <span v-if="adv" class="ra-live-value">{{ levelOn ? `min ${Math.round(minLevel)} dBFS` : 'level check off' }}</span>
      <span id="sgate-live-level-state" class="ra-gate-state-pill" :class="levelState.cls">
        {{ levelState.text }}
      </span>
    </div>
    <div class="ra-gate-live-track">
      <div id="sgate-live-level-bar" class="ra-gate-live-fill" :style="live && live.levelDb !== null ? { width: `${levelPercent(live.levelDb).toFixed(1)}%` } : undefined"></div>
      <template v-if="levelOn">
        <div class="ra-gate-close-marker" :style="{ left: `${levelPercent(minLevel - LEVEL_HYSTERESIS_DB).toFixed(1)}%` }" title="Stays open down to this level"></div>
        <div class="ra-gate-thresh-marker" :style="{ left: `${levelPercent(minLevel).toFixed(1)}%` }" title="Minimum Voice Level (opens above)"></div>
      </template>
    </div>
    <div v-if="adv || (isFallback && isModelMissing)" class="ra-gate-live-foot">
      <span v-if="adv">Decision latency: <strong id="sgate-live-latency">{{ live && live.latencyMs !== null ? `${live.latencyMs.toFixed(1)} ms` : '-- ms' }}</strong></span>
      <span v-if="isFallback && isModelMissing" class="ra-text-warn">No model installed: “{{ live?.backend }}” is in use</span>
      <span v-if="adv">Inference: <strong id="sgate-live-infer">{{ live && live.inferUs !== null ? `${Math.round(live.inferUs)} µs` : '-- µs' }}</strong></span>
    </div>
    <div v-if="live && live.fault" class="ra-aec-loop-warning">
      <span>Speech detector fault: the gate follows its fail policy ({{ settings.failPolicy === 'fail_closed' ? 'muted' : 'passing audio' }}). Switch the node off and on again, or restart the app.</span>
    </div>
    <div v-else-if="live && isFallback && !isModelMissing" class="ra-aec-loop-warning">
      <span>The chosen detector’s model is not loaded, so “{{ live.backend }}” is in use.</span>
    </div>
    <div v-else-if="live && live.clipRisk" class="ra-aec-loop-warning">
      <span>Detector decides later than the lookahead: word onsets may be clipped. Increase Lookahead.</span>
    </div>
  </div>
</template>
