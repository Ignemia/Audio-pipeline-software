<script setup lang="ts">
import { computed } from 'vue';
import { MUTE_LABEL, PASS_THROUGH_LABEL, SPEECH_GATE_FAIL_LABEL } from '../../constants/settingLabels';
import { SpeechGateUiConstants } from '../../constants/speechGateUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { settingsOf } from '../../workstation/nodeSettings';
import { isModelMissing } from '../../workstation/speechGateModelStore';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import { releaseSlider } from '../../workstation/releaseSlider';
import {
  closeThresholdLimit, durationText, lookaheadToPlace, LOG_SLIDER_STEPS, onsetToPlace,
  placeToLookahead, placeToOnset, sensitivityOf, sensitivityThresholds,
} from '../../workstation/speechGateParams';
import {
  CLOSE_DELAY_MARKS, LOOKAHEAD_MARKS, LOOKAHEAD_SHORT_MARKS, MIN_LEVEL_MARKS, MIN_SPEECH_MARKS, SENSITIVITY_MARKS,
} from '../../workstation/sliderScales';
import RaSliderScale from './RaSliderScale.vue';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import type { SliderSpec } from './sliderSpec';
import RaSubTabs from './RaSubTabs.vue';
import RaSpeechGateLiveCard from './RaSpeechGateLiveCard.vue';
import RaSpeechGateModelCard from './RaSpeechGateModelCard.vue';

// Popup for SpeechGateNode (plan v2.1 §4): Basic shows the common settings; Advanced exposes
// every SpeechGateParamKeys value with the backend's ranges.
const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('speech_gate', props.nodeState));

/** The Basic sensitivity that gives the open probability in use. */
const sensitivity = computed(() => sensitivityOf(settings.value.onThresh));

/** The highest close probability now, and the close probability the gate uses: never above it. */
const maxOffThresh = computed(() => closeThresholdLimit(settings.value.onThresh));
const offThresh = computed(() => Math.min(settings.value.offThresh, maxOffThresh.value));

/** The look-ahead as its slider shows it while dragged. */
const lookahead = releaseSlider(() => settings.value.lookaheadMs, lookaheadToPlace, placeToLookahead);

// The settings that Basic and Advanced both show.
const minLevelSlider = computed((): SliderSpec => {
  const { minLevelDb } = settings.value;
  return {
    id: 'ra-val-sgate-min-level', inputId: 'ra-slider-sgate-min-level', label: 'Minimum Voice Level', help: 'sgate_min_level',
    value: minLevelDb, ...SpeechGateUiConstants.MIN_LEVEL_SLIDER, text: minLevelDb <= SpeechGateUiConstants.MIN_LEVEL_SLIDER.min ? 'Off' : `${Math.round(minLevelDb)} dBFS`,
  };
});
const minSpeechSlider = computed((): SliderSpec => ({
  id: 'ra-val-sgate-min-speech', inputId: 'ra-slider-sgate-min-speech', label: 'Minimum Speech Time', help: 'sgate_min_speech',
  value: onsetToPlace(settings.value.onsetMs), min: 0, max: LOG_SLIDER_STEPS, step: 1, text: durationText(settings.value.onsetMs),
}));
const closeDelaySlider = computed((): SliderSpec => ({
  id: 'ra-val-sgate-close-delay', inputId: 'ra-slider-sgate-close-delay', label: 'Close Delay', help: 'sgate_hangover',
  value: settings.value.hangoverMs, ...SpeechGateUiConstants.BASIC_CLOSE_DELAY_SLIDER, text: `${Math.round(settings.value.hangoverMs)} ms`,
}));
const lookaheadSlider = computed((): SliderSpec => ({
  id: 'ra-val-sgate-lookahead', inputId: 'ra-slider-sgate-lookahead', label: 'Look-ahead', help: 'sgate_lookahead',
  value: lookahead.place, min: 0, max: LOG_SLIDER_STEPS, step: 1, text: durationText(lookahead.value),
}));

/** A value set by hand leaves the preset. */
function markCustom(): void {
  props.nodeState.preset = 'custom';
  clearPresetSelection();
}

/** Write a value the presets also set. */
function setOwned(key: string, value: number): void {
  props.nodeState[key] = value;
  markCustom();
}

/** The one Basic slider sets both probability thresholds. */
function onSensitivity(sens: number): void {
  const { onThresh, offThresh } = sensitivityThresholds(sens);
  props.nodeState.sensitivity = sens;
  props.nodeState.onThresh = onThresh;
  props.nodeState.offThresh = offThresh;
  markCustom();
}

/** Take the Minimum Speech Time from its slider. */
function setMinimumSpeech(place: number): void {
  props.nodeState.onsetMs = placeToOnset(place);
}

/** Applied on release (change), not while dragging: every new lookahead re-arms the delay line. */
function onLookahead(place: number): void {
  setOwned('lookaheadMs', lookahead.release(place));
}

/** Set the open threshold and keep the close threshold below it. */
function setOpenThreshold(value: number): void {
  setOwned('onThresh', value);
  if (settings.value.offThresh > maxOffThresh.value) props.nodeState.offThresh = maxOffThresh.value;
}
</script>

<template>
  <div class="ra-param-grid">
    <RaSubTabs v-if="!adv" :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><RaSpeechGateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #model><RaSpeechGateModelCard :adv="adv" /></template>
      <template #detection>
        <RaParamSlider :slider="{
          id: 'ra-val-sgate-sens', inputId: 'ra-slider-sgate-sens', label: 'Speech Sensitivity', help: 'sgate_sensitivity',
          value: sensitivity, ...SpeechGateUiConstants.SENSITIVITY_SLIDER, text: String(sensitivity)
        }" @change="onSensitivity($event)">
          <RaSliderScale :marks="SENSITIVITY_MARKS" />
        </RaParamSlider>
        <RaParamSlider :slider="minLevelSlider" @change="nodeState.minLevelDb = $event">
          <RaSliderScale :marks="MIN_LEVEL_MARKS" />
        </RaParamSlider>
        <RaParamChoice label="Gate Output" help="sgate_output"
          :options="[{ value: 'gate', label: 'Mute Non-Speech' }, { value: 'observe', label: 'Detect Only (Pass Audio)' }]"
          :value="settings.gateMode === 'observe' ? 'observe' : 'gate'" @change="applyPopupToggle('gateMode', $event)" />
      </template>
      <template #timing>
        <RaParamSlider :slider="minSpeechSlider" @change="setMinimumSpeech($event)">
          <RaSliderScale :marks="MIN_SPEECH_MARKS" />
        </RaParamSlider>
        <RaParamSlider :slider="closeDelaySlider" @change="setOwned('hangoverMs', $event)">
          <RaSliderScale :marks="CLOSE_DELAY_MARKS" />
        </RaParamSlider>
        <RaParamSlider class="ra-param-card--wide" :slider="lookaheadSlider" @change="lookahead.drag($event)" @release="onLookahead($event)">
          <RaSliderScale :marks="LOOKAHEAD_MARKS" />
        </RaParamSlider>
      </template>
    </RaSubTabs>
    <RaSubTabs v-else :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><RaSpeechGateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #model><RaSpeechGateModelCard :adv="adv" /></template>
      <template #detection>
        <RaParamChoice label="Detector Backend" help="sgate_backend"
          :options="[{ value: 'silero_onnx', label: 'Silero VAD (Neural)' }, { value: 'heuristic', label: 'Heuristic (Built‑in)' }]"
          :value="settings.backend === 'heuristic' ? 'heuristic' : 'silero_onnx'"
          @change="applyPopupToggle('backend', $event)" />
        <RaParamSlider :slider="{
          id: 'ra-val-sgate-on', label: 'Open Probability', help: 'sgate_thresholds', value: settings.onThresh,
          ...SpeechGateUiConstants.PROBABILITY_SCALE, lowest: SpeechGateUiConstants.ON_THRESH_SLIDER.min, text: settings.onThresh.toFixed(2)
        }" @change="setOpenThreshold($event)" />
        <RaParamSlider :slider="{
          id: 'ra-val-sgate-off', label: 'Close Probability', help: 'sgate_thresholds', value: offThresh,
          ...SpeechGateUiConstants.PROBABILITY_SCALE, highest: maxOffThresh,
          text: offThresh.toFixed(2)
        }" @change="setOwned('offThresh', $event)" />
        <RaParamSlider :slider="minLevelSlider" @change="nodeState.minLevelDb = $event" />
        <RaParamSlider :slider="{
          label: 'Probability Smoothing', help: 'sgate_smoothing', value: settings.smoothMs,
          ...SpeechGateUiConstants.SMOOTH_SLIDER, text: `${Math.round(settings.smoothMs)} ms`
        }" @change="nodeState.smoothMs = $event" />
      </template>
      <template #timing>
        <RaParamSlider :slider="lookaheadSlider" @change="lookahead.drag($event)" @release="onLookahead($event)">
          <RaSliderScale :marks="LOOKAHEAD_SHORT_MARKS" />
        </RaParamSlider>
        <RaParamSlider :slider="{ ...closeDelaySlider, label: 'Close Delay (Hangover)', ...SpeechGateUiConstants.HANGOVER_SLIDER }"
          @change="setOwned('hangoverMs', $event)" />
        <RaParamSlider :slider="{
          label: 'Minimum Open Hold', help: 'sgate_min_hold', value: settings.minHoldMs,
          ...SpeechGateUiConstants.MIN_HOLD_SLIDER, text: `${Math.round(settings.minHoldMs)} ms`
        }" @change="setOwned('minHoldMs', $event)" />
        <RaParamSlider :slider="minSpeechSlider" @change="setMinimumSpeech($event)" />
        <RaParamSlider :slider="{
          label: 'Fade In (Attack)', help: 'sgate_attack', value: settings.attackMs,
          ...SpeechGateUiConstants.ATTACK_SLIDER, text: `${settings.attackMs.toFixed(1)} ms`
        }" @change="nodeState.attackMs = $event" />
        <RaParamSlider :slider="{
          label: 'Fade Out (Release)', help: 'sgate_release', value: settings.releaseMs,
          ...SpeechGateUiConstants.RELEASE_SLIDER, text: `${Math.round(settings.releaseMs)} ms`
        }" @change="setOwned('releaseMs', $event)" />
      </template>
      <template #output>
        <RaParamSlider :slider="{
          label: 'Level when closed', help: 'sgate_floor', value: settings.floorDb, ...SpeechGateUiConstants.FLOOR_SLIDER,
          text: settings.floorDb <= SpeechGateUiConstants.FLOOR_SLIDER.min ? 'Full Mute' : `${Math.round(settings.floorDb)} dB`
        }" @change="nodeState.floorDb = $event" />
        <RaParamChoice :label="SPEECH_GATE_FAIL_LABEL" help="sgate_fail_policy"
          :options="[{ value: 'fail_open', label: PASS_THROUGH_LABEL }, { value: 'fail_closed', label: MUTE_LABEL }]"
          :value="settings.failPolicy === 'fail_closed' ? 'fail_closed' : 'fail_open'"
          @change="applyPopupToggle('failPolicy', $event)" />
        <RaParamChoice class="ra-param-card--wide" label="Push-to-Talk Release Alignment" help="sgate_ptt_align"
          :text="settings.pttReleaseAlign !== false ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On (Hold Key Through Tail)' }, { value: false, label: 'Off (Release At Decision)' }]"
          :value="settings.pttReleaseAlign !== false" @change="applyPopupToggle('pttReleaseAlign', $event)" />
      </template>
    </RaSubTabs>
  </div>
</template>
