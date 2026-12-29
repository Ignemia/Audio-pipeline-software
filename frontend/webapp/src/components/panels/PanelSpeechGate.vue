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
import HelpBtn from './HelpBtn.vue';
import SliderScale from './SliderScale.vue';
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
    <div class="ra-param-card ra-param-card--wide ra-param-card--accent">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Singing Opens Gate</span><HelpBtn help-key="sgate_singing" /></span>
        <span class="ra-param-val">{{ settings.singingOpensGate ? 'On' : 'Off (Speech Only)' }}</span>
      </div>
      <div class="ra-seg-options" role="group" aria-label="Singing Opens Gate">
        <button id="btn-sgate-singing-off" class="ra-seg-opt-btn" :class="{ 'is-active': !settings.singingOpensGate }" :aria-pressed="!settings.singingOpensGate" @click="applyPopupToggle('singingOpensGate', false)">Speech Only</button>
        <button id="btn-sgate-singing-on" class="ra-seg-opt-btn" :class="{ 'is-active': Boolean(settings.singingOpensGate) }" :aria-pressed="Boolean(settings.singingOpensGate)" @click="applyPopupToggle('singingOpensGate', true)">Speech + Singing</button>
      </div>
      <SpeechGateSingingHint v-if="settings.singingOpensGate && !isCompact" />
    </div>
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
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Gate Output</span><HelpBtn help-key="sgate_output" /></span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Gate Output">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.gateMode !== 'observe' }" :aria-pressed="settings.gateMode !== 'observe'" @click="applyPopupToggle('gateMode', 'gate')">Mute Non-Speech</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.gateMode === 'observe' }" :aria-pressed="settings.gateMode === 'observe'" @click="applyPopupToggle('gateMode', 'observe')">Detect Only (Pass Audio)</button>
          </div>
        </div>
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
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Detector Backend</span><HelpBtn help-key="sgate_backend" /></span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Detector Backend">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.backend !== 'heuristic' && settings.backend !== 'resonant_cnn' }" :aria-pressed="settings.backend !== 'heuristic' && settings.backend !== 'resonant_cnn'" @click="applyPopupToggle('backend', 'silero_onnx')">Silero VAD (Neural)</button>
            <button id="btn-sgate-backend-cnn" class="ra-seg-opt-btn" :class="{ 'is-active': settings.backend === 'resonant_cnn' }" :aria-pressed="settings.backend === 'resonant_cnn'" @click="applyPopupToggle('backend', 'resonant_cnn')">ResonantVAD (Own CNN)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.backend === 'heuristic' }" :aria-pressed="settings.backend === 'heuristic'" @click="applyPopupToggle('backend', 'heuristic')">Heuristic (Built&#8209;in)</button>
          </div>
        </div>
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
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Fail Policy</span><HelpBtn help-key="sgate_fail_policy" /></span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Fail Policy">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.failPolicy !== 'fail_closed' }" :aria-pressed="settings.failPolicy !== 'fail_closed'" @click="applyPopupToggle('failPolicy', 'fail_open')">Fail Open (Pass Audio)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.failPolicy === 'fail_closed' }" :aria-pressed="settings.failPolicy === 'fail_closed'" @click="applyPopupToggle('failPolicy', 'fail_closed')">Fail Closed (Mute)</button>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Push-to-Talk Release Alignment</span><HelpBtn help-key="sgate_ptt_align" /></span>
            <span class="ra-param-val">{{ settings.pttReleaseAlign !== false ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Push-to-Talk Release Alignment">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.pttReleaseAlign !== false }" :aria-pressed="settings.pttReleaseAlign !== false" @click="applyPopupToggle('pttReleaseAlign', true)">On (Hold Key Through Tail)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': settings.pttReleaseAlign === false }" :aria-pressed="settings.pttReleaseAlign === false" @click="applyPopupToggle('pttReleaseAlign', false)">Off (Release At Decision)</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
