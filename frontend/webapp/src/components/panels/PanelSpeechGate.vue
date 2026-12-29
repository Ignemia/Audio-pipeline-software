<script setup lang="ts">
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { clampNumber } from '../../../../shared/src/types/common';
import { isModelMissing } from '../../workstation/speechGateModelStore';
import { isCompact } from '../../workstation/windowLayout';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';
import SpeechGateLiveCard from './SpeechGateLiveCard.vue';
import SpeechGateModelCard from './SpeechGateModelCard.vue';
import SpeechGateSingingHint from './SpeechGateSingingHint.vue';

// Popup for SpeechGateNode (plan v2.1 §4, Q5): the "Singing opens gate" toggle sits at the top of
// Basic mode; Advanced exposes every SpeechGateParamKeys value with the backend's ranges.
const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
/** A node value as a number; the fallback without one. */
const n = (v: unknown, d = 0): number => (v === undefined || v === null ? d : Number(v));
/** The number of the slider or field an event came from. */
const val = (ev: Event): number => parseFloat((ev.target as HTMLInputElement).value);

// Lookahead (pre-roll), plan 13-001c: log-scaled 20 ms .. 4 s, default 120 ms (SpeechGateConstants).
const LOOKAHEAD_MIN_MS = 20;
const LOOKAHEAD_MAX_MS = 4000;
const LOOKAHEAD_DEFAULT_MS = 120;
// Mirrors SpeechGateConstants: on = 0.80 - 0.60 s/100 (clamped 0.06..0.95), off = max(0.01, on - 0.15).
const SENS_ON_AT_ZERO = 0.8;
const SENS_ON_SPAN = 0.6;
const SENS_OFF_GAP = 0.15;
const THRESH_GAP_MIN = 0.05;
// Minimum Speech Time (onsetMs): log-scaled 20 ms .. 3 s so the short end stays precise.
const ONSET_MIN_MS = 20;
const ONSET_MAX_MS = 3000;
const ONSET_STEPS = 1000;
/** The place of the Minimum Speech Time on its logarithmic slider. */
const onsetToPos = (ms: number): number =>
  Math.round((Math.log(Math.max(ONSET_MIN_MS, ms) / ONSET_MIN_MS) / Math.log(ONSET_MAX_MS / ONSET_MIN_MS)) * ONSET_STEPS);
/** The Minimum Speech Time of a slider place, in round steps. */
const posToOnset = (pos: number): number => {
  const ms = ONSET_MIN_MS * Math.pow(ONSET_MAX_MS / ONSET_MIN_MS, pos / ONSET_STEPS);
  return clampNumber(ms < 200 ? Math.round(ms / 5) * 5 : Math.round(ms / 10) * 10, ONSET_MIN_MS, ONSET_MAX_MS);
};
/** The place of the look-ahead on its logarithmic slider. */
const lookaheadToPos = (ms: number): number =>
  Math.round((Math.log(Math.max(LOOKAHEAD_MIN_MS, ms) / LOOKAHEAD_MIN_MS) / Math.log(LOOKAHEAD_MAX_MS / LOOKAHEAD_MIN_MS)) * ONSET_STEPS);
/** The look-ahead of a slider place, in round steps. */
const posToLookahead = (pos: number): number => {
  const ms = LOOKAHEAD_MIN_MS * Math.pow(LOOKAHEAD_MAX_MS / LOOKAHEAD_MIN_MS, pos / ONSET_STEPS);
  const step = ms < 200 ? 5 : ms < 1000 ? 10 : 50;
  return clampNumber(Math.round(ms / step) * step, LOOKAHEAD_MIN_MS, LOOKAHEAD_MAX_MS);
};
/** A time as milliseconds or seconds. */
const onsetText = (ms: number): string => (ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${Math.round(ms)} ms`);

/** A value set by hand leaves the preset. */
function markCustom(): void {
  props.s.preset = 'custom';
  clearPresetSelection();
}

/** Write a value the presets also set. */
function setOwned(key: string, value: number): void {
  props.s[key] = value;
  markCustom();
}

/** The one Basic slider sets both probability thresholds. */
function onSensitivity(ev: Event): void {
  const sens = val(ev);
  const on = clampNumber(SENS_ON_AT_ZERO - (SENS_ON_SPAN * sens) / 100, 0.06, 0.95);
  props.s.sensitivity = sens;
  props.s.onThresh = Math.round(on * 1000) / 1000;
  props.s.offThresh = Math.round(Math.max(0.01, on - SENS_OFF_GAP) * 1000) / 1000;
  markCustom();
}

/** Take the Minimum Speech Time from its slider. */
function onOnset(ev: Event): void {
  props.s.onsetMs = posToOnset(val(ev));
}

/** Applied on release (change), not while dragging: every new lookahead re-arms the delay line. */
function onLookahead(ev: Event): void {
  setOwned('lookaheadMs', posToLookahead(val(ev)));
}

/** Set the open threshold and keep the close threshold below it. */
function onOnThresh(ev: Event): void {
  setOwned('onThresh', val(ev));
  const maxOff = Math.max(0.01, n(props.s.onThresh) - THRESH_GAP_MIN);
  if (n(props.s.offThresh) > maxOff) props.s.offThresh = Math.round(maxOff * 100) / 100;
}

</script>

<template>
  <div class="ra-param-grid">
    <div class="ra-param-card ra-param-card--wide ra-param-card--accent">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>Singing Opens Gate</span><HelpBtn k="sgate_singing" /></span>
        <span class="ra-param-val">{{ s.singingOpensGate ? 'On' : 'Off (Speech Only)' }}</span>
      </div>
      <div class="ra-seg-options">
        <button id="btn-sgate-singing-off" class="ra-seg-opt-btn" :class="{ 'is-active': !s.singingOpensGate }" @click="applyPopupToggle('singingOpensGate', false)">Speech Only</button>
        <button id="btn-sgate-singing-on" class="ra-seg-opt-btn" :class="{ 'is-active': Boolean(s.singingOpensGate) }" @click="applyPopupToggle('singingOpensGate', true)">Speech + Singing</button>
      </div>
      <SpeechGateSingingHint v-if="s.singingOpensGate && !isCompact" />
    </div>
    <SubTabs v-if="!adv" :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><SpeechGateLiveCard :s="s" /></template>
      <template #model><SpeechGateSingingHint v-if="s.singingOpensGate && isCompact" /><SpeechGateModelCard /></template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Speech Sensitivity</span><HelpBtn k="sgate_sensitivity" /></span>
            <span id="val-sgate-sens" class="ra-param-val">{{ Math.round(n(s.sensitivity, 50)) }}</span>
          </div>
          <input id="slider-sgate-sens" type="range" class="ra-param-slider" min="0" max="100" step="1" :value="n(s.sensitivity, 50)" @input="onSensitivity">
          <div class="ra-param-scale">
            <span>Clear Speech Only</span><span>Balanced</span><span>Whispers Too</span>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Voice Level</span><HelpBtn k="sgate_min_level" /></span>
            <span id="val-sgate-min-level" class="ra-param-val">{{ n(s.minLevelDb, -50) <= -80 ? 'Off' : `${Math.round(n(s.minLevelDb, -50))} dBFS` }}</span>
          </div>
          <input id="slider-sgate-min-level" type="range" class="ra-param-slider" min="-80" max="-10" step="1" :value="n(s.minLevelDb, -50)" @input="s.minLevelDb = val($event)">
          <div class="ra-param-scale">
            <span>Off (-80)</span><span>Far Voices (-50)</span><span>Close Mic (-10)</span>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Gate Output</span></span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.gateMode !== 'observe' }" @click="applyPopupToggle('gateMode', 'gate')">Mute Non-Speech</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.gateMode === 'observe' }" @click="applyPopupToggle('gateMode', 'observe')">Detect Only (Pass Audio)</button>
          </div>
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Speech Time</span><HelpBtn k="sgate_min_speech" /></span>
            <span id="val-sgate-min-speech" class="ra-param-val">{{ onsetText(n(s.onsetMs, 40)) }}</span>
          </div>
          <input id="slider-sgate-min-speech" type="range" class="ra-param-slider" min="0" :max="ONSET_STEPS" step="1" :value="onsetToPos(n(s.onsetMs, 40))" @input="onOnset">
          <div class="ra-param-scale">
            <span>20 ms</span><span>Ignore Clicks (40–80 ms)</span><span>3 s</span>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Close Delay</span><HelpBtn k="sgate_hangover" /></span>
            <span id="val-sgate-close-delay" class="ra-param-val">{{ Math.round(n(s.hangoverMs, 300)) }} ms</span>
          </div>
          <input id="slider-sgate-close-delay" type="range" class="ra-param-slider" min="100" max="1500" step="10" :value="n(s.hangoverMs, 300)" @input="setOwned('hangoverMs', val($event))">
          <div class="ra-param-scale">
            <span>Snappy (100 ms)</span><span>Natural Pauses</span><span>Smooth (1.5 s)</span>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead (Pre-Roll)</span><HelpBtn k="sgate_lookahead" /></span>
            <span id="val-sgate-lookahead" class="ra-param-val">{{ onsetText(n(s.lookaheadMs, LOOKAHEAD_DEFAULT_MS)) }}</span>
          </div>
          <input id="slider-sgate-lookahead" type="range" class="ra-param-slider" min="0" :max="ONSET_STEPS" step="1" :value="lookaheadToPos(n(s.lookaheadMs, LOOKAHEAD_DEFAULT_MS))" @change="onLookahead">
          <div class="ra-param-scale">
            <span>Fast (20 ms)</span><span>Safe Onsets (120 ms)</span><span>Max (4 s)</span>
          </div>
        </div>
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv" :is-split="isModelMissing">
      <template #live><SpeechGateLiveCard :s="s" /></template>
      <template #model><SpeechGateSingingHint v-if="s.singingOpensGate && isCompact" /><SpeechGateModelCard /></template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Detector Backend</span><HelpBtn k="sgate_backend" /></span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.backend !== 'heuristic' && s.backend !== 'resonant_cnn' }" @click="applyPopupToggle('backend', 'silero_onnx')">Silero VAD (Neural)</button>
            <button id="btn-sgate-backend-cnn" class="ra-seg-opt-btn" :class="{ 'is-active': s.backend === 'resonant_cnn' }" @click="applyPopupToggle('backend', 'resonant_cnn')">ResonantVAD (Own CNN)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.backend === 'heuristic' }" @click="applyPopupToggle('backend', 'heuristic')">Heuristic (Built&#8209;in)</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Open Probability</span><HelpBtn k="sgate_thresholds" /></span>
            <span id="val-sgate-on" class="ra-param-val">{{ n(s.onThresh, 0.5).toFixed(2) }}</span>
          </div>
          <input type="range" class="ra-param-slider" min="0.06" max="0.95" step="0.01" :value="n(s.onThresh, 0.5)" @input="onOnThresh">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Close Probability</span><HelpBtn k="sgate_thresholds" /></span>
            <span id="val-sgate-off" class="ra-param-val">{{ n(s.offThresh, 0.35).toFixed(2) }}</span>
          </div>
          <input type="range" class="ra-param-slider" min="0.01" :max="Math.max(0.01, n(s.onThresh, 0.5) - THRESH_GAP_MIN)" step="0.01" :value="n(s.offThresh, 0.35)" @input="setOwned('offThresh', val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Voice Level</span><HelpBtn k="sgate_min_level" /></span>
            <span class="ra-param-val">{{ n(s.minLevelDb, -50) <= -80 ? 'Off' : `${Math.round(n(s.minLevelDb, -50))} dBFS` }}</span>
          </div>
          <input type="range" class="ra-param-slider" min="-80" max="-10" step="1" :value="n(s.minLevelDb, -50)" @input="s.minLevelDb = val($event)">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Probability Smoothing</span></span>
            <span class="ra-param-val">{{ Math.round(n(s.smoothMs, 20)) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" min="0" max="100" step="1" :value="n(s.smoothMs, 20)" @input="s.smoothMs = val($event)">
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead (Pre-Roll)</span><HelpBtn k="sgate_lookahead" /></span>
            <span id="val-sgate-lookahead-adv" class="ra-param-val">{{ onsetText(n(s.lookaheadMs, LOOKAHEAD_DEFAULT_MS)) }}</span>
          </div>
          <input id="slider-sgate-lookahead-adv" type="range" class="ra-param-slider" min="0" :max="ONSET_STEPS" step="1" :value="lookaheadToPos(n(s.lookaheadMs, LOOKAHEAD_DEFAULT_MS))" @change="onLookahead">
          <div class="ra-param-scale">
            <span>Fast (20 ms)</span><span>Safe Onsets (120 ms)</span><span>Max (4 s)</span>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Close Delay (Hangover)</span><HelpBtn k="sgate_hangover" /></span>
            <span class="ra-param-val">{{ Math.round(n(s.hangoverMs, 300)) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" min="0" max="1500" step="10" :value="n(s.hangoverMs, 300)" @input="setOwned('hangoverMs', val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Open Hold</span></span>
            <span class="ra-param-val">{{ Math.round(n(s.minHoldMs, 150)) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" min="0" max="1000" step="10" :value="n(s.minHoldMs, 150)" @input="setOwned('minHoldMs', val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Minimum Speech Time</span><HelpBtn k="sgate_min_speech" /></span>
            <span class="ra-param-val">{{ onsetText(n(s.onsetMs, 40)) }}</span>
          </div>
          <input type="range" class="ra-param-slider" min="0" :max="ONSET_STEPS" step="1" :value="onsetToPos(n(s.onsetMs, 40))" @input="onOnset">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Fade In (Attack)</span></span>
            <span class="ra-param-val">{{ n(s.attackMs, 5).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" min="1" max="20" step="0.5" :value="n(s.attackMs, 5)" @input="s.attackMs = val($event)">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Fade Out (Release)</span></span>
            <span class="ra-param-val">{{ Math.round(n(s.releaseMs, 40)) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" min="5" max="300" step="5" :value="n(s.releaseMs, 40)" @input="setOwned('releaseMs', val($event))">
        </div>
      </template>
      <template #output>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Closed Floor</span></span>
            <span class="ra-param-val">{{ n(s.floorDb, -120) <= -120 ? 'Full Mute' : `${Math.round(n(s.floorDb))} dB` }}</span>
          </div>
          <input type="range" class="ra-param-slider" min="-120" max="0" step="1" :value="n(s.floorDb, -120)" @input="s.floorDb = val($event)">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Fail Policy</span><HelpBtn k="sgate_fail_policy" /></span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.failPolicy !== 'fail_closed' }" @click="applyPopupToggle('failPolicy', 'fail_open')">Fail Open (Pass Audio)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.failPolicy === 'fail_closed' }" @click="applyPopupToggle('failPolicy', 'fail_closed')">Fail Closed (Mute)</button>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Push-to-Talk Release Alignment</span></span>
            <span class="ra-param-val">{{ s.pttReleaseAlign !== false ? 'On' : 'Off' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.pttReleaseAlign !== false }" @click="applyPopupToggle('pttReleaseAlign', true)">On (Hold Key Through Tail)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.pttReleaseAlign === false }" @click="applyPopupToggle('pttReleaseAlign', false)">Off (Release At Decision)</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
