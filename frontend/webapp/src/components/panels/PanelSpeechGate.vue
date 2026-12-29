<script setup lang="ts">
import { computed } from 'vue';
import { SpeechGateUiConstants } from '../../constants/speechGateUiConstants';
import type { NodeBaseState, NodeId, SpeechGateNodeState } from '../../types/pipeline';
import { isModelMissing } from '../../workstation/speechGateModelStore';
import { isCompact } from '../../workstation/windowLayout';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import { releaseSlider } from '../../workstation/releaseSlider';
import {
  closeThresholdLimit, durationText, lookaheadToPlace, LOG_SLIDER_STEPS, LOOKAHEAD_DEFAULT_MS, onsetToPlace,
  placeToLookahead, placeToOnset, sensitivityOf, sensitivityThresholds,
} from '../../workstation/speechGateParams';
import {
  CLOSE_DELAY_MARKS, LOOKAHEAD_MARKS, LOOKAHEAD_SHORT_MARKS, MIN_LEVEL_MARKS, MIN_SPEECH_MARKS, SENSITIVITY_MARKS,
} from '../../workstation/sliderScales';
import HelpBtn from './HelpBtn.vue';
import SliderScale from './SliderScale.vue';
import SubTabs from './SubTabs.vue';
import SpeechGateLiveCard from './SpeechGateLiveCard.vue';
import SpeechGateModelCard from './SpeechGateModelCard.vue';
import SpeechGateSingingHint from './SpeechGateSingingHint.vue';
import { inputNumber } from '../../workstation/inputEvents';
import { numberOr } from '../../workstation/apiValues';

// Popup for SpeechGateNode (plan v2.1 §4, Q5): the "Singing opens gate" toggle sits at the top of
// Basic mode; Advanced exposes every SpeechGateParamKeys value with the backend's ranges.
const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The same settings, with the values of a set typed. */
const settings = computed(() => props.nodeState as SpeechGateNodeState);

/** The Basic sensitivity that gives the open probability in use. */
const sensitivity = computed(() => sensitivityOf(numberOr(props.nodeState.onThresh, 0.5)));

/** The look-ahead as its slider shows it while dragged. */
const lookahead = releaseSlider(() => numberOr(props.nodeState.lookaheadMs, LOOKAHEAD_DEFAULT_MS), lookaheadToPlace, placeToLookahead);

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
function onSensitivity(ev: Event): void {
  const sens = inputNumber(ev);
  const { onThresh, offThresh } = sensitivityThresholds(sens);
  props.nodeState.sensitivity = sens;
  props.nodeState.onThresh = onThresh;
  props.nodeState.offThresh = offThresh;
  markCustom();
}

/** Take the Minimum Speech Time from its slider. */
function setMinimumSpeech(ev: Event): void {
  props.nodeState.onsetMs = placeToOnset(inputNumber(ev));
}

/** Applied on release (change), not while dragging: every new lookahead re-arms the delay line. */
function onLookahead(ev: Event): void {
  setOwned('lookaheadMs', lookahead.release(inputNumber(ev)));
}

/** Set the open threshold and keep the close threshold below it. */
function setOpenThreshold(ev: Event): void {
  setOwned('onThresh', inputNumber(ev));
  const maxOff = closeThresholdLimit(numberOr(props.nodeState.onThresh));
  if (numberOr(props.nodeState.offThresh) > maxOff) props.nodeState.offThresh = Math.round(maxOff * 100) / 100;
}
</script>

<template>
  <div class="ra-param-grid">
    <div class="ra-param-card ra-param-card--wide ra-param-card--accent">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Singing Opens Gate</span><HelpBtn help-key="sgate_singing" /></span>
        <span class="ra-param-val">{{ nodeState.singingOpensGate ? 'On' : 'Off (Speech Only)' }}</span>
      </div>
      <div class="ra-seg-options" role="group" aria-label="Singing Opens Gate">
        <button id="btn-sgate-singing-off" class="ra-seg-opt-btn" :class="{ 'is-active': !nodeState.singingOpensGate }" :aria-pressed="!nodeState.singingOpensGate" @click="applyPopupToggle('singingOpensGate', false)">Speech Only</button>
        <button id="btn-sgate-singing-on" class="ra-seg-opt-btn" :class="{ 'is-active': Boolean(nodeState.singingOpensGate) }" :aria-pressed="Boolean(nodeState.singingOpensGate)" @click="applyPopupToggle('singingOpensGate', true)">Speech + Singing</button>
      </div>
      <SpeechGateSingingHint v-if="nodeState.singingOpensGate && !isCompact" />
    </div>
    <SubTabs v-if="!adv" :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><SpeechGateLiveCard :node-state="nodeState" /></template>
      <template #model><SpeechGateSingingHint v-if="nodeState.singingOpensGate && isCompact" /><SpeechGateModelCard /></template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Speech Sensitivity</span><HelpBtn help-key="sgate_sensitivity" /></span>
            <span id="val-sgate-sens" class="ra-param-val">{{ sensitivity }}</span>
          </div>
          <input id="slider-sgate-sens" type="range" aria-label="Speech Sensitivity" class="ra-param-slider" v-bind="SpeechGateUiConstants.SENSITIVITY_SLIDER" :value="sensitivity" @input="onSensitivity">
          <SliderScale :marks="SENSITIVITY_MARKS" />
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Voice Level</span><HelpBtn help-key="sgate_min_level" /></span>
            <span id="val-sgate-min-level" class="ra-param-val">{{ numberOr(nodeState.minLevelDb, -50) <= -80 ? 'Off' : `${Math.round(numberOr(nodeState.minLevelDb, -50))} dBFS` }}</span>
          </div>
          <input id="slider-sgate-min-level" type="range" aria-label="Minimum Voice Level" class="ra-param-slider" v-bind="SpeechGateUiConstants.MIN_LEVEL_SLIDER" :value="numberOr(nodeState.minLevelDb, -50)" @input="nodeState.minLevelDb = inputNumber($event)">
          <SliderScale :marks="MIN_LEVEL_MARKS" />
        </div>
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
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Speech Time</span><HelpBtn help-key="sgate_min_speech" /></span>
            <span id="val-sgate-min-speech" class="ra-param-val">{{ durationText(numberOr(nodeState.onsetMs, 40)) }}</span>
          </div>
          <input id="slider-sgate-min-speech" type="range" aria-label="Minimum Speech Time" class="ra-param-slider" min="0" :max="LOG_SLIDER_STEPS" step="1" :value="onsetToPlace(numberOr(nodeState.onsetMs, 40))" :aria-valuetext="durationText(numberOr(nodeState.onsetMs, 40))" @input="setMinimumSpeech">
          <SliderScale :marks="MIN_SPEECH_MARKS" />
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Close Delay</span><HelpBtn help-key="sgate_hangover" /></span>
            <span id="val-sgate-close-delay" class="ra-param-val">{{ Math.round(numberOr(nodeState.hangoverMs, 300)) }} ms</span>
          </div>
          <input id="slider-sgate-close-delay" type="range" aria-label="Close Delay" class="ra-param-slider" v-bind="SpeechGateUiConstants.BASIC_CLOSE_DELAY_SLIDER" :value="numberOr(nodeState.hangoverMs, 300)" @input="setOwned('hangoverMs', inputNumber($event))">
          <SliderScale :marks="CLOSE_DELAY_MARKS" />
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead (Pre-Roll)</span><HelpBtn help-key="sgate_lookahead" /></span>
            <span id="val-sgate-lookahead" class="ra-param-val">{{ durationText(lookahead.value) }}</span>
          </div>
          <input id="slider-sgate-lookahead" type="range" aria-label="Lookahead (Pre-Roll)" class="ra-param-slider" min="0" :max="LOG_SLIDER_STEPS" step="1" :value="lookahead.place" :aria-valuetext="durationText(lookahead.value)" @input="lookahead.drag(inputNumber($event))" @change="onLookahead">
          <SliderScale :marks="LOOKAHEAD_MARKS" />
        </div>
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><SpeechGateLiveCard :node-state="nodeState" /></template>
      <template #model><SpeechGateSingingHint v-if="nodeState.singingOpensGate && isCompact" /><SpeechGateModelCard /></template>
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
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Open Probability</span><HelpBtn help-key="sgate_thresholds" /></span>
            <span id="val-sgate-on" class="ra-param-val">{{ numberOr(nodeState.onThresh, 0.5).toFixed(2) }}</span>
          </div>
          <input type="range" aria-label="Open Probability" class="ra-param-slider" v-bind="SpeechGateUiConstants.ON_THRESH_SLIDER" :value="numberOr(nodeState.onThresh, 0.5)" @input="setOpenThreshold">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Close Probability</span><HelpBtn help-key="sgate_thresholds" /></span>
            <span id="val-sgate-off" class="ra-param-val">{{ numberOr(nodeState.offThresh, 0.35).toFixed(2) }}</span>
          </div>
          <input type="range" aria-label="Close Probability" class="ra-param-slider" v-bind="SpeechGateUiConstants.OFF_THRESH_SLIDER" :max="closeThresholdLimit(numberOr(nodeState.onThresh, 0.5))" :value="numberOr(nodeState.offThresh, 0.35)" @input="setOwned('offThresh', inputNumber($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Voice Level</span><HelpBtn help-key="sgate_min_level" /></span>
            <span class="ra-param-val">{{ numberOr(nodeState.minLevelDb, -50) <= -80 ? 'Off' : `${Math.round(numberOr(nodeState.minLevelDb, -50))} dBFS` }}</span>
          </div>
          <input type="range" aria-label="Minimum Voice Level" class="ra-param-slider" v-bind="SpeechGateUiConstants.MIN_LEVEL_SLIDER" :value="numberOr(nodeState.minLevelDb, -50)" @input="nodeState.minLevelDb = inputNumber($event)">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Probability Smoothing</span><HelpBtn help-key="sgate_smoothing" /></span>
            <span class="ra-param-val">{{ Math.round(numberOr(nodeState.smoothMs, 20)) }} ms</span>
          </div>
          <input type="range" aria-label="Probability Smoothing" class="ra-param-slider" v-bind="SpeechGateUiConstants.SMOOTH_SLIDER" :value="numberOr(nodeState.smoothMs, 20)" @input="nodeState.smoothMs = inputNumber($event)">
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead (Pre-Roll)</span><HelpBtn help-key="sgate_lookahead" /></span>
            <span id="val-sgate-lookahead-adv" class="ra-param-val">{{ durationText(lookahead.value) }}</span>
          </div>
          <input id="slider-sgate-lookahead-adv" type="range" aria-label="Lookahead (Pre-Roll)" class="ra-param-slider" min="0" :max="LOG_SLIDER_STEPS" step="1" :value="lookahead.place" :aria-valuetext="durationText(lookahead.value)" @input="lookahead.drag(inputNumber($event))" @change="onLookahead">
          <SliderScale :marks="LOOKAHEAD_SHORT_MARKS" />
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Close Delay (Hangover)</span><HelpBtn help-key="sgate_hangover" /></span>
            <span class="ra-param-val">{{ Math.round(numberOr(nodeState.hangoverMs, 300)) }} ms</span>
          </div>
          <input type="range" aria-label="Close Delay (Hangover)" class="ra-param-slider" v-bind="SpeechGateUiConstants.HANGOVER_SLIDER" :value="numberOr(nodeState.hangoverMs, 300)" @input="setOwned('hangoverMs', inputNumber($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Open Hold</span><HelpBtn help-key="sgate_min_hold" /></span>
            <span class="ra-param-val">{{ Math.round(numberOr(nodeState.minHoldMs, 150)) }} ms</span>
          </div>
          <input type="range" aria-label="Minimum Open Hold" class="ra-param-slider" v-bind="SpeechGateUiConstants.MIN_HOLD_SLIDER" :value="numberOr(nodeState.minHoldMs, 150)" @input="setOwned('minHoldMs', inputNumber($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Speech Time</span><HelpBtn help-key="sgate_min_speech" /></span>
            <span class="ra-param-val">{{ durationText(numberOr(nodeState.onsetMs, 40)) }}</span>
          </div>
          <input type="range" aria-label="Minimum Speech Time" class="ra-param-slider" min="0" :max="LOG_SLIDER_STEPS" step="1" :value="onsetToPlace(numberOr(nodeState.onsetMs, 40))" :aria-valuetext="durationText(numberOr(nodeState.onsetMs, 40))" @input="setMinimumSpeech">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Fade In (Attack)</span><HelpBtn help-key="sgate_attack" /></span>
            <span class="ra-param-val">{{ numberOr(nodeState.attackMs, 5).toFixed(1) }} ms</span>
          </div>
          <input type="range" aria-label="Fade In (Attack)" class="ra-param-slider" v-bind="SpeechGateUiConstants.ATTACK_SLIDER" :value="numberOr(nodeState.attackMs, 5)" @input="nodeState.attackMs = inputNumber($event)">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Fade Out (Release)</span><HelpBtn help-key="sgate_release" /></span>
            <span class="ra-param-val">{{ Math.round(numberOr(nodeState.releaseMs, 40)) }} ms</span>
          </div>
          <input type="range" aria-label="Fade Out (Release)" class="ra-param-slider" v-bind="SpeechGateUiConstants.RELEASE_SLIDER" :value="numberOr(nodeState.releaseMs, 40)" @input="setOwned('releaseMs', inputNumber($event))">
        </div>
      </template>
      <template #output>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Closed Floor</span><HelpBtn help-key="sgate_floor" /></span>
            <span class="ra-param-val">{{ numberOr(nodeState.floorDb, -120) <= -120 ? 'Full Mute' : `${Math.round(numberOr(nodeState.floorDb))} dB` }}</span>
          </div>
          <input type="range" aria-label="Closed Floor" class="ra-param-slider" v-bind="SpeechGateUiConstants.FLOOR_SLIDER" :value="numberOr(nodeState.floorDb, -120)" @input="nodeState.floorDb = inputNumber($event)">
        </div>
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
            <span class="ra-param-val">{{ nodeState.pttReleaseAlign !== false ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Push-to-Talk Release Alignment">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.pttReleaseAlign !== false }" :aria-pressed="nodeState.pttReleaseAlign !== false" @click="applyPopupToggle('pttReleaseAlign', true)">On (Hold Key Through Tail)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.pttReleaseAlign === false }" :aria-pressed="nodeState.pttReleaseAlign === false" @click="applyPopupToggle('pttReleaseAlign', false)">Off (Release At Decision)</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
