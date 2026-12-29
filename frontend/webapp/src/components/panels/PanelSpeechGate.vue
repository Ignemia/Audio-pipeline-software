<script setup lang="ts">
import { computed } from 'vue';
import { SpeechGateUiConstants } from '../../constants/speechGateUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { settingsOf } from '../../workstation/nodeSettings';
import { isModelMissing } from '../../workstation/speechGateModelStore';
import { isCompact } from '../../workstation/windowLayout';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import { releaseSlider } from '../../workstation/releaseSlider';
import {
  closeThresholdLimit, durationText, lookaheadToPlace, LOG_SLIDER_STEPS, onsetToPlace,
  placeToLookahead, placeToOnset, sensitivityOf, sensitivityThresholds,
} from '../../workstation/speechGateParams';
import {
  CLOSE_DELAY_MARKS, LOOKAHEAD_MARKS, LOOKAHEAD_SHORT_MARKS, MIN_LEVEL_MARKS, MIN_SPEECH_MARKS, SENSITIVITY_MARKS,
} from '../../workstation/sliderScales';
import SliderScale from './SliderScale.vue';
import ParamChoice from './ParamChoice.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import SpeechGateLiveCard from './SpeechGateLiveCard.vue';
import SpeechGateModelCard from './SpeechGateModelCard.vue';
import SpeechGateSingingHint from './SpeechGateSingingHint.vue';

// Popup for SpeechGateNode (plan v2.1 §4, Q5): the "Singing opens gate" toggle sits at the top of
// Basic mode; Advanced exposes every SpeechGateParamKeys value with the backend's ranges.
const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('speech_gate', props.nodeState));

/** The Basic sensitivity that gives the open probability in use. */
const sensitivity = computed(() => sensitivityOf(settings.value.onThresh));

/** The look-ahead as its slider shows it while dragged. */
const lookahead = releaseSlider(() => settings.value.lookaheadMs, lookaheadToPlace, placeToLookahead);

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
  const maxOff = closeThresholdLimit(settings.value.onThresh);
  if (settings.value.offThresh > maxOff) props.nodeState.offThresh = Math.round(maxOff * 100) / 100;
}
</script>

<template>
  <div class="ra-param-grid">
    <ParamChoice class="ra-param-card--wide ra-param-card--accent" label="Singing Opens Gate" help="sgate_singing"
      :text="settings.singingOpensGate ? 'On' : 'Off (Speech Only)'"
      :options="[{ value: false, label: 'Speech Only', id: 'btn-sgate-singing-off' }, { value: true, label: 'Speech + Singing', id: 'btn-sgate-singing-on' }]"
      :value="Boolean(settings.singingOpensGate)" @change="applyPopupToggle('singingOpensGate', $event)">
      <SpeechGateSingingHint v-if="settings.singingOpensGate && !isCompact" />
    </ParamChoice>
    <SubTabs v-if="!adv" :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><SpeechGateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #model><SpeechGateSingingHint v-if="settings.singingOpensGate && isCompact" /><SpeechGateModelCard :adv="adv" /></template>
      <template #detection>
        <ParamSlider :slider="{
          id: 'val-sgate-sens', inputId: 'slider-sgate-sens', label: 'Speech Sensitivity', help: 'sgate_sensitivity',
          value: sensitivity, ...SpeechGateUiConstants.SENSITIVITY_SLIDER, text: String(sensitivity)
        }" @change="onSensitivity($event)">
          <SliderScale :marks="SENSITIVITY_MARKS" />
        </ParamSlider>
        <ParamSlider :slider="{
          id: 'val-sgate-min-level', inputId: 'slider-sgate-min-level', label: 'Minimum Voice Level',
          help: 'sgate_min_level', value: settings.minLevelDb, ...SpeechGateUiConstants.MIN_LEVEL_SLIDER,
          text: settings.minLevelDb <= -80 ? 'Off' : `${Math.round(settings.minLevelDb)} dBFS`
        }" @change="nodeState.minLevelDb = $event">
          <SliderScale :marks="MIN_LEVEL_MARKS" />
        </ParamSlider>
        <ParamChoice label="Gate Output" help="sgate_output"
          :options="[{ value: 'gate', label: 'Mute Non-Speech' }, { value: 'observe', label: 'Detect Only (Pass Audio)' }]"
          :value="settings.gateMode === 'observe' ? 'observe' : 'gate'" @change="applyPopupToggle('gateMode', $event)" />
      </template>
      <template #timing>
        <ParamSlider :slider="{
          id: 'val-sgate-min-speech', inputId: 'slider-sgate-min-speech', label: 'Minimum Speech Time',
          help: 'sgate_min_speech', value: onsetToPlace(settings.onsetMs), min: 0, max: LOG_SLIDER_STEPS, step: 1,
          text: durationText(settings.onsetMs)
        }" @change="setMinimumSpeech($event)">
          <SliderScale :marks="MIN_SPEECH_MARKS" />
        </ParamSlider>
        <ParamSlider :slider="{
          id: 'val-sgate-close-delay', inputId: 'slider-sgate-close-delay', label: 'Close Delay',
          help: 'sgate_hangover', value: settings.hangoverMs, ...SpeechGateUiConstants.BASIC_CLOSE_DELAY_SLIDER,
          text: `${Math.round(settings.hangoverMs)} ms`
        }" @change="setOwned('hangoverMs', $event)">
          <SliderScale :marks="CLOSE_DELAY_MARKS" />
        </ParamSlider>
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-sgate-lookahead', inputId: 'slider-sgate-lookahead', label: 'Lookahead (Pre-Roll)',
          help: 'sgate_lookahead', value: lookahead.place, min: 0, max: LOG_SLIDER_STEPS, step: 1,
          text: durationText(lookahead.value)
        }" @change="lookahead.drag($event)" @release="onLookahead($event)">
          <SliderScale :marks="LOOKAHEAD_MARKS" />
        </ParamSlider>
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><SpeechGateLiveCard :node-state="nodeState" :adv="adv" /></template>
      <template #model><SpeechGateSingingHint v-if="settings.singingOpensGate && isCompact" /><SpeechGateModelCard :adv="adv" /></template>
      <template #detection>
        <ParamChoice label="Detector Backend" help="sgate_backend"
          :options="[{ value: 'silero_onnx', label: 'Silero VAD (Neural)' }, { value: 'resonant_cnn', label: 'ResonantVAD (Own CNN)', id: 'btn-sgate-backend-cnn' }, { value: 'heuristic', label: 'Heuristic (Built‑in)' }]"
          :value="settings.backend === 'heuristic' || settings.backend === 'resonant_cnn' ? settings.backend : 'silero_onnx'"
          @change="applyPopupToggle('backend', $event)" />
        <ParamSlider :slider="{
          id: 'val-sgate-on', label: 'Open Probability', help: 'sgate_thresholds', value: settings.onThresh,
          ...SpeechGateUiConstants.ON_THRESH_SLIDER, text: settings.onThresh.toFixed(2)
        }" @change="setOpenThreshold($event)" />
        <ParamSlider :slider="{
          id: 'val-sgate-off', label: 'Close Probability', help: 'sgate_thresholds', value: settings.offThresh,
          ...SpeechGateUiConstants.OFF_THRESH_SLIDER, max: closeThresholdLimit(settings.onThresh),
          text: settings.offThresh.toFixed(2)
        }" @change="setOwned('offThresh', $event)" />
        <ParamSlider :slider="{
          label: 'Minimum Voice Level', help: 'sgate_min_level', value: settings.minLevelDb,
          ...SpeechGateUiConstants.MIN_LEVEL_SLIDER,
          text: settings.minLevelDb <= -80 ? 'Off' : `${Math.round(settings.minLevelDb)} dBFS`
        }" @change="nodeState.minLevelDb = $event" />
        <ParamSlider :slider="{
          label: 'Probability Smoothing', help: 'sgate_smoothing', value: settings.smoothMs,
          ...SpeechGateUiConstants.SMOOTH_SLIDER, text: `${Math.round(settings.smoothMs)} ms`
        }" @change="nodeState.smoothMs = $event" />
      </template>
      <template #timing>
        <ParamSlider :slider="{
          id: 'val-sgate-lookahead-adv', inputId: 'slider-sgate-lookahead-adv', label: 'Lookahead (Pre-Roll)',
          help: 'sgate_lookahead', value: lookahead.place, min: 0, max: LOG_SLIDER_STEPS, step: 1,
          text: durationText(lookahead.value)
        }" @change="lookahead.drag($event)" @release="onLookahead($event)">
          <SliderScale :marks="LOOKAHEAD_SHORT_MARKS" />
        </ParamSlider>
        <ParamSlider :slider="{
          label: 'Close Delay (Hangover)', help: 'sgate_hangover', value: settings.hangoverMs,
          ...SpeechGateUiConstants.HANGOVER_SLIDER, text: `${Math.round(settings.hangoverMs)} ms`
        }" @change="setOwned('hangoverMs', $event)" />
        <ParamSlider :slider="{
          label: 'Minimum Open Hold', help: 'sgate_min_hold', value: settings.minHoldMs,
          ...SpeechGateUiConstants.MIN_HOLD_SLIDER, text: `${Math.round(settings.minHoldMs)} ms`
        }" @change="setOwned('minHoldMs', $event)" />
        <ParamSlider :slider="{
          label: 'Minimum Speech Time', help: 'sgate_min_speech', value: onsetToPlace(settings.onsetMs), min: 0,
          max: LOG_SLIDER_STEPS, step: 1, text: durationText(settings.onsetMs)
        }" @change="setMinimumSpeech($event)" />
        <ParamSlider :slider="{
          label: 'Fade In (Attack)', help: 'sgate_attack', value: settings.attackMs,
          ...SpeechGateUiConstants.ATTACK_SLIDER, text: `${settings.attackMs.toFixed(1)} ms`
        }" @change="nodeState.attackMs = $event" />
        <ParamSlider :slider="{
          label: 'Fade Out (Release)', help: 'sgate_release', value: settings.releaseMs,
          ...SpeechGateUiConstants.RELEASE_SLIDER, text: `${Math.round(settings.releaseMs)} ms`
        }" @change="setOwned('releaseMs', $event)" />
      </template>
      <template #output>
        <ParamSlider :slider="{
          label: 'Closed Floor', help: 'sgate_floor', value: settings.floorDb, ...SpeechGateUiConstants.FLOOR_SLIDER,
          text: settings.floorDb <= -120 ? 'Full Mute' : `${Math.round(settings.floorDb)} dB`
        }" @change="nodeState.floorDb = $event" />
        <ParamChoice label="Fail Policy" help="sgate_fail_policy"
          :options="[{ value: 'fail_open', label: 'Fail Open (Pass Audio)' }, { value: 'fail_closed', label: 'Fail Closed (Mute)' }]"
          :value="settings.failPolicy === 'fail_closed' ? 'fail_closed' : 'fail_open'"
          @change="applyPopupToggle('failPolicy', $event)" />
        <ParamChoice class="ra-param-card--wide" label="Push-to-Talk Release Alignment" help="sgate_ptt_align"
          :text="settings.pttReleaseAlign !== false ? 'On' : 'Off'"
          :options="[{ value: true, label: 'On (Hold Key Through Tail)' }, { value: false, label: 'Off (Release At Decision)' }]"
          :value="settings.pttReleaseAlign !== false" @change="applyPopupToggle('pttReleaseAlign', $event)" />
      </template>
    </SubTabs>
  </div>
</template>
