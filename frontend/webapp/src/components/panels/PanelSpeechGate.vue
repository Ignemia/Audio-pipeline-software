<script setup lang="ts">
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { applyPopupToggle, clearPresetSelection } from '../../workstation/wsPopup';
import HelpBtn from './HelpBtn.vue';
import SpeechGateLiveCard from './SpeechGateLiveCard.vue';

// Popup for SpeechGateNode (plan v2.1 §4, Q5): the "Singing opens gate" toggle sits at the top of
// Basic mode; Advanced exposes every SpeechGateParamKeys value with the backend's ranges.
const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
const n = (v: unknown, d = 0): number => (v === undefined || v === null ? d : Number(v));
const val = (ev: Event): number => parseFloat((ev.target as HTMLInputElement).value);

const LOOKAHEAD_CHOICES = [20, 40, 60, 100, 150, 200, 250];
// Mirrors SpeechGateConstants: on = 0.80 - 0.60 s/100 (clamped 0.06..0.95), off = max(0.01, on - 0.15).
const SENS_ON_AT_ZERO = 0.8;
const SENS_ON_SPAN = 0.6;
const SENS_OFF_GAP = 0.15;
const THRESH_GAP_MIN = 0.05;

function markCustom(): void {
  props.s.preset = 'custom';
  clearPresetSelection();
}

function setOwned(key: string, value: number): void {
  props.s[key] = value;
  markCustom();
}

function onSensitivity(ev: Event): void {
  const sens = val(ev);
  const on = Math.min(0.95, Math.max(0.06, SENS_ON_AT_ZERO - (SENS_ON_SPAN * sens) / 100));
  props.s.sensitivity = sens;
  props.s.onThresh = Math.round(on * 1000) / 1000;
  props.s.offThresh = Math.round(Math.max(0.01, on - SENS_OFF_GAP) * 1000) / 1000;
  markCustom();
}

function onOnThresh(ev: Event): void {
  setOwned('onThresh', val(ev));
  const maxOff = Math.max(0.01, n(props.s.onThresh) - THRESH_GAP_MIN);
  if (n(props.s.offThresh) > maxOff) props.s.offThresh = Math.round(maxOff * 100) / 100;
}

function toggleOwned(key: string, value: number): void {
  markCustom();
  applyPopupToggle(key, value);
}
</script>

<template>
  <div class="ra-param-grid">
    <div class="ra-param-card" style="border-color: var(--accent);">
      <div class="ra-param-label-row">
        <span class="ra-param-name-wrap"><span>🎤 Singing Opens Gate</span><HelpBtn k="sgate_singing" /></span>
        <span class="ra-param-val">{{ s.singingOpensGate ? 'On' : 'Off (Speech Only)' }}</span>
      </div>
      <div class="ra-seg-options">
        <button id="btn-sgate-singing-off" class="ra-seg-opt-btn" :class="{ 'is-active': !s.singingOpensGate }" @click="applyPopupToggle('singingOpensGate', false)">Speech Only</button>
        <button id="btn-sgate-singing-on" class="ra-seg-opt-btn" :class="{ 'is-active': Boolean(s.singingOpensGate) }" @click="applyPopupToggle('singingOpensGate', true)">Speech + Singing</button>
      </div>
      <div v-if="s.singingOpensGate" style="font-size:9.5px; color:var(--text-dim); margin-top:4px;">
        Separate singing detection needs the ResonantVAD-CNN detector (13-002). Silero already tends to treat singing as speech.
      </div>
    </div>
    <SpeechGateLiveCard :s="s" />
    <template v-if="!adv">
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Speech Sensitivity</span><HelpBtn k="sgate_sensitivity" /></span>
          <span id="val-sgate-sens" class="ra-param-val">{{ Math.round(n(s.sensitivity, 50)) }}</span>
        </div>
        <input id="slider-sgate-sens" type="range" class="ra-param-slider" min="0" max="100" step="1" :value="n(s.sensitivity, 50)" @input="onSensitivity">
        <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
          <span>Clear Speech Only</span><span>Balanced</span><span>Whispers Too</span>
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
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Lookahead (Pre-Roll)</span><HelpBtn k="sgate_lookahead" /></span>
          <span class="ra-param-val">{{ n(s.lookaheadMs, 150) }} ms</span>
        </div>
        <div class="ra-seg-options">
          <button v-for="ms in [100, 150, 200]" :key="ms" class="ra-seg-opt-btn" :class="{ 'is-active': n(s.lookaheadMs) === ms }" @click="toggleOwned('lookaheadMs', ms)">{{ ms }} ms</button>
        </div>
      </div>
    </template>
    <template v-else>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Detector Backend</span><HelpBtn k="sgate_backend" /></span>
        </div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.backend !== 'heuristic' }" @click="applyPopupToggle('backend', 'silero_onnx')">Silero VAD (Neural)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.backend === 'heuristic' }" @click="applyPopupToggle('backend', 'heuristic')">Heuristic (Built-in)</button>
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
          <span class="ra-param-name-wrap"><span>Lookahead (Pre-Roll)</span><HelpBtn k="sgate_lookahead" /></span>
          <span class="ra-param-val">{{ n(s.lookaheadMs, 150) }} ms</span>
        </div>
        <div class="ra-seg-options">
          <button v-for="ms in LOOKAHEAD_CHOICES" :key="ms" class="ra-seg-opt-btn" :class="{ 'is-active': n(s.lookaheadMs) === ms }" @click="toggleOwned('lookaheadMs', ms)">{{ ms }}</button>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Hangover</span><HelpBtn k="sgate_hangover" /></span>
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
          <span class="ra-param-name-wrap"><span>Onset Debounce</span></span>
          <span class="ra-param-val">{{ Math.round(n(s.onsetMs)) }} ms</span>
        </div>
        <input type="range" class="ra-param-slider" min="0" max="200" step="5" :value="n(s.onsetMs)" @input="s.onsetMs = val($event)">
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
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Probability Smoothing</span></span>
          <span class="ra-param-val">{{ Math.round(n(s.smoothMs, 20)) }} ms</span>
        </div>
        <input type="range" class="ra-param-slider" min="0" max="100" step="1" :value="n(s.smoothMs, 20)" @input="s.smoothMs = val($event)">
      </div>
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
      <div class="ra-param-card">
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
  </div>
</template>
