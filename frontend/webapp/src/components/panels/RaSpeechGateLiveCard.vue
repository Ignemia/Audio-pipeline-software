<script setup lang="ts">
import { computed } from 'vue';
import { clampNumber } from '../../../../shared/src/types/common';
import { SPEECH_GATE_WORDS } from '../../constants/gateStates';
import { MUTE_LABEL, PASS_THROUGH_LABEL, SPEECH_GATE_FAIL_LABEL } from '../../constants/settingLabels';
import { SpeechGateUiConstants } from '../../constants/speechGateUiConstants';
import type { NodeBaseState } from '../../types/pipeline';
import { settingsOf } from '../../workstation/nodeSettings';
import { runningDetectorName } from '../../workstation/speechDetectorTexts';
import { isModelMissing } from '../../workstation/speechGateModelStore';
import { liveTelemetry } from '../../workstation/telemetryAge';
import { speechGateSentence } from '../../workstation/liveSentences';
import { dbText, levelPercent } from '../../workstation/liveTelemetry';
import { speechGateReading } from '../../workstation/nodeReadings';

// Live readout of the SpeechGateNode telemetry (SpeechGateTelemetryKeys): probability meter with
// open/close markers, FSM state pill, backend, decision latency and fault / model-missing banners.
const props = defineProps<{ nodeState: NodeBaseState; adv: boolean }>();
const settings = computed(() => settingsOf('speech_gate', props.nodeState));
/** A probability as a place on the bar. */
const probabilityPercent = (probability: number): number => clampNumber(probability * 100, 0, 100);
const onPct = computed(() => probabilityPercent(settings.value.onThresh).toFixed(1));
const offPct = computed(() => probabilityPercent(settings.value.offThresh).toFixed(1));
const minLevel = computed(() => settings.value.minLevelDb);
const levelOn = computed(() => minLevel.value > SpeechGateUiConstants.MIN_LEVEL_SLIDER.min);

const live = computed(() => speechGateReading(liveTelemetry.value));
const probability = computed(() => live.value?.probability ?? 0);
/** The name of the detector that runs. */
const detector = computed(() => runningDetectorName(liveTelemetry.value));

const stateClasses = computed(() => {
  const reading = live.value;
  if (!reading) return {};
  return {
    'is-open': !reading.hasFault && reading.state === 'ACTIVE',
    'is-hold': !reading.hasFault && reading.state === 'ONSET_DEBOUNCE',
    'is-release': !reading.hasFault && reading.state === 'HANGOVER',
    'is-closed': reading.hasFault || reading.state === 'SILENT',
  };
});

const pillText = computed(() => {
  const reading = live.value;
  if (!reading) return 'IDLE';
  if (reading.hasFault) return 'FAULT';
  if (reading.warmupRemaining > 0) return 'WARM-UP';
  return SPEECH_GATE_WORDS[settings.value.gateMode][reading.state];
});
/** The pill of the level check: its words and its colour. */
const levelState = computed((): { text: string; cls: string } => {
  const reading = live.value;
  if (!reading || reading.isLevelGateOpen === null) return { text: 'NO DATA', cls: '' };
  if (!levelOn.value) return { text: 'OFF', cls: '' };
  return reading.isLevelGateOpen ? { text: 'LOUD ENOUGH', cls: 'is-open' } : { text: 'TOO QUIET', cls: 'is-closed' };
});
/** Another detector stands in for the chosen one. */
const isFallback = computed(() => Boolean(live.value && live.value.isModelMissing && settings.value.backend !== 'heuristic'));
</script>

<template>
  <div class="ra-live-card ra-live-card--gate">
    <div class="ra-live-card__head ra-live-card__head--gate">
      <span>{{ adv ? 'Live Speech Probability' : speechGateSentence(liveTelemetry) }}</span>
      <span v-if="adv" id="ra-sgate-live-prob" class="ra-live-card__pill">{{ live ? `p = ${probability.toFixed(2)}` : 'p = --' }}</span>
      <span v-if="adv" id="ra-sgate-live-backend" class="ra-live-card__pill">{{ detector || '--' }}</span>
      <span v-if="adv" id="ra-sgate-live-state" class="ra-gate-meter__state" :class="stateClasses">{{ pillText }}</span>
    </div>
    <div class="ra-gate-meter__track">
      <div id="ra-sgate-live-bar" class="ra-gate-meter__fill" :style="live ? { width: `${probabilityPercent(probability).toFixed(1)}%` } : undefined"></div>
      <div class="ra-gate-meter__close" :style="{ left: `${offPct}%` }" :title="adv ? 'Close Threshold (probability)' : 'Below this it is no longer speech'"></div>
      <div class="ra-gate-meter__threshold" :style="{ left: `${onPct}%` }" :title="adv ? 'Open Threshold (probability)' : 'Above this it counts as speech'"></div>
    </div>
    <div class="ra-live-card__head ra-live-card__head--gate ra-live-card__head--next">
      <span>{{ adv ? 'Live Input Level' : 'Your level' }}</span>
      <span v-if="adv" id="ra-sgate-live-level" class="ra-live-card__pill">{{ dbText(live?.inputLevelDbfs ?? null, 'dBFS') }}</span>
      <span v-if="adv" class="ra-live-card__pill">{{ levelOn ? `min ${Math.round(minLevel)} dBFS` : 'level check off' }}</span>
      <span id="ra-sgate-live-level-state" class="ra-gate-meter__state" :class="levelState.cls">
        {{ levelState.text }}
      </span>
    </div>
    <div class="ra-gate-meter__track">
      <div id="ra-sgate-live-level-bar" class="ra-gate-meter__fill" :style="live && live.inputLevelDbfs !== null ? { width: `${levelPercent(live.inputLevelDbfs).toFixed(1)}%` } : undefined"></div>
      <template v-if="levelOn">
        <div class="ra-gate-meter__close" :style="{ left: `${levelPercent(minLevel - SpeechGateUiConstants.LEVEL_HYSTERESIS_DB).toFixed(1)}%` }" title="Stays open down to this level"></div>
        <div class="ra-gate-meter__threshold" :style="{ left: `${levelPercent(minLevel).toFixed(1)}%` }" title="Minimum Voice Level (opens above)"></div>
      </template>
    </div>
    <div v-if="adv || (isFallback && isModelMissing)" class="ra-gate-meter__foot">
      <span v-if="adv">Decision latency: <strong id="ra-sgate-live-latency">{{ dbText(live?.decisionLatencyMs ?? null, 'ms') }}</strong></span>
      <span v-if="isFallback && isModelMissing" class="ra-text-warn">No model installed: “{{ detector }}” is in use</span>
      <span v-if="adv">Inference: <strong id="ra-sgate-live-infer">{{ live && live.inferenceUs !== null ? `${Math.round(live.inferenceUs)} µs` : '-- µs' }}</strong></span>
    </div>
    <div v-if="live && live.hasFault" class="ra-warning">
      <span>Speech detector fault: "{{ SPEECH_GATE_FAIL_LABEL }}" is set to {{ settings.failPolicy === 'fail_closed' ? MUTE_LABEL : PASS_THROUGH_LABEL }}. Switch the filter off and on again, or restart the app.</span>
    </div>
    <div v-else-if="live && isFallback && !isModelMissing" class="ra-warning">
      <span>The chosen detector’s model is not loaded, so “{{ detector }}” is in use.</span>
    </div>
    <div v-else-if="live && live.isOnsetAtRisk" class="ra-warning">
      <span>Speech is noticed too late: the starts of words may be cut off. Increase Look-ahead.</span>
    </div>
  </div>
</template>
