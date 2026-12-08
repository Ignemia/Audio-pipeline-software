<script setup lang="ts">
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { applyPopupToggle } from '../../workstation/wsPopup';
import AecSoloGuardBanner from './AecSoloGuardBanner.vue';
import GateLiveCard from './GateLiveCard.vue';
import HelpBtn from './HelpBtn.vue';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
const n = (v: unknown, d = 0): number => (v === undefined || v === null ? d : Number(v));
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;
// Plan 13-001c: mirrors GateConstants Basic look-ahead choices (0 = Off).
const LOOKAHEAD_BASIC_MS = [0, 5, 10, 20, 40];
const lookaheadLabel = (ms: number): string => (ms <= 0 ? 'Off' : `${ms} ms`);

function onBasicThresh(ev: Event): void {
  props.s.thresh = parseFloat(val(ev));
  props.s.closeThresh = Math.max(-80, Number(props.s.thresh) - 6.0);
}
</script>

<template>
  <div class="ra-param-grid">
    <AecSoloGuardBanner />
    <GateLiveCard :s="s" :adv="adv" />
    <template v-if="!adv">
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Noise Sensitivity (Threshold)</span><HelpBtn k="gate_thresh" /></span>
          <span id="val-thresh" class="ra-param-val">{{ n(s.thresh).toFixed(1) }} dB</span>
        </div>
        <input id="slider-gate-thresh" type="range" class="ra-param-slider" min="-54" max="-30" step="1" :value="s.thresh" @input="onBasicThresh">
        <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
          <span>Quiet Room (-54 dB)</span>
          <span>Normal (-48 dB)</span>
          <span>Noisy Room (-30 dB)</span>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Muting Style</span><HelpBtn k="gate_floor" /></span>
        </div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.floor === -18 }" @click="applyPopupToggle('floor', -18, 'basic')">Natural Broadcast (-18 dB)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.floor === -40 }" @click="applyPopupToggle('floor', -40, 'basic')">Clean Room (-40 dB)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.floor === -80 }" @click="applyPopupToggle('floor', -80, 'basic')">Hard Mute (-80 dB)</button>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Pre-Open (Lookahead)</span><HelpBtn k="gate_lookahead" /></span>
          <span id="val-gate-lookahead" class="ra-param-val">{{ lookaheadLabel(n(s.lookaheadMs)) }}</span>
        </div>
        <div class="ra-seg-options">
          <button v-for="ms in LOOKAHEAD_BASIC_MS" :key="ms" class="ra-seg-opt-btn" :class="{ 'is-active': n(s.lookaheadMs) === ms }" @click="applyPopupToggle('lookaheadMs', ms, 'basic')">{{ lookaheadLabel(ms) }}</button>
        </div>
      </div>
    </template>
    <template v-else>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Open Threshold</span><HelpBtn k="gate_thresh" /></span>
          <span id="val-thresh" class="ra-param-val">{{ n(s.thresh).toFixed(1) }} dB</span>
        </div>
        <input id="slider-gate-thresh" type="range" class="ra-param-slider" min="-80" max="0" step="0.5" :value="s.thresh" @input="s.thresh = parseFloat(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Close Hysteresis</span><HelpBtn k="gate_close_thresh" /></span>
          <span id="val-close-thresh" class="ra-param-val">{{ n(s.closeThresh).toFixed(1) }} dB</span>
        </div>
        <input id="slider-gate-close-thresh" type="range" class="ra-param-slider" min="-80" max="0" step="0.5" :value="s.closeThresh" @input="s.closeThresh = parseFloat(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Attack Time</span><HelpBtn k="gate_attack" /></span>
          <span id="val-attack" class="ra-param-val">{{ n(s.attack).toFixed(1) }} ms</span>
        </div>
        <input type="range" class="ra-param-slider" min="0.5" max="50" step="0.5" :value="s.attack" @input="s.attack = parseFloat(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Pre-Open (Lookahead)</span><HelpBtn k="gate_lookahead" /></span>
          <span id="val-gate-lookahead-adv" class="ra-param-val">{{ n(s.lookaheadMs).toFixed(1) }} ms</span>
        </div>
        <input type="range" class="ra-param-slider" min="0" max="50" step="0.5" :value="n(s.lookaheadMs)" @input="s.lookaheadMs = parseFloat(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Hold Duration</span><HelpBtn k="gate_hold" /></span>
          <span id="val-hold" class="ra-param-val">{{ s.hold }} ms</span>
        </div>
        <input type="range" class="ra-param-slider" min="0" max="500" step="5" :value="s.hold" @input="s.hold = parseInt(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Release Time</span><HelpBtn k="gate_release" /></span>
          <span id="val-release" class="ra-param-val">{{ s.release }} ms</span>
        </div>
        <input type="range" class="ra-param-slider" min="10" max="1000" step="5" :value="s.release" @input="s.release = parseInt(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Floor Attenuation</span><HelpBtn k="gate_floor" /></span>
          <span id="val-floor" class="ra-param-val">{{ s.floor }} dB</span>
        </div>
        <input type="range" class="ra-param-slider" min="-96" max="0" step="1" :value="s.floor" @input="s.floor = parseInt(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Level Detector Mode</span></span>
          <span class="ra-param-val">{{ s.detectMode || 'RMS' }}</span>
        </div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': (s.detectMode || 'RMS') === 'RMS' }" @click="applyPopupToggle('detectMode', 'RMS', 'adv')">RMS Envelope (Vocal Smooth)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.detectMode === 'Peak' }" @click="applyPopupToggle('detectMode', 'Peak', 'adv')">Peak Detector (Transient Fast)</button>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>RMS Integration Window</span></span>
          <span id="val-gate-rms-win" class="ra-param-val">{{ n(s.rmsWindowMs, 15).toFixed(1) }} ms</span>
        </div>
        <input type="range" class="ra-param-slider" min="2" max="50" step="0.5" :value="n(s.rmsWindowMs, 15)" @input="s.rmsWindowMs = parseFloat(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Sidechain Voice Bandpass</span></span>
          <span class="ra-param-val">{{ s.sidechainEnabled !== false ? 'On' : 'Off' }}</span>
        </div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.sidechainEnabled !== false }" @click="applyPopupToggle('sidechainEnabled', true, 'adv')">On (Bandpass)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.sidechainEnabled === false }" @click="applyPopupToggle('sidechainEnabled', false, 'adv')">Off (Fullband)</button>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Auto Floor Guard (Anti-Latch)</span></span>
          <span class="ra-param-val">{{ s.autoFloorMargin !== false ? 'On (+6.5/+2.5 dB)' : 'Off (Manual)' }}</span>
        </div>
        <div class="ra-seg-options">
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.autoFloorMargin !== false }" @click="applyPopupToggle('autoFloorMargin', true, 'adv')">On (Safe Guard)</button>
          <button class="ra-seg-opt-btn" :class="{ 'is-active': s.autoFloorMargin === false }" @click="applyPopupToggle('autoFloorMargin', false, 'adv')">Off (Fixed)</button>
        </div>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Sidechain High-Pass</span></span>
          <span id="val-gate-sc-hpf" class="ra-param-val">{{ Math.round(n(s.sidechainHpfHz, 250)) }} Hz</span>
        </div>
        <input type="range" class="ra-param-slider" min="20" max="500" step="10" :value="n(s.sidechainHpfHz, 250)" @input="s.sidechainHpfHz = parseFloat(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Sidechain Low-Pass</span></span>
          <span id="val-gate-sc-lpf" class="ra-param-val">{{ Math.round(n(s.sidechainLpfHz, 4500)) }} Hz</span>
        </div>
        <input type="range" class="ra-param-slider" min="1500" max="20000" step="100" :value="n(s.sidechainLpfHz, 4500)" @input="s.sidechainLpfHz = parseFloat(val($event))">
      </div>
    </template>
  </div>
</template>
