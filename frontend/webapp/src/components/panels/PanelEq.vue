<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { clampBandFrequency, formatHz, generateLogFrequencies, parseHz, resampleGains } from '../../workstation/eqMath';
import { popup } from '../../workstation/wsState';
import EqCanvas from './EqCanvas.vue';
import HelpBtn from './HelpBtn.vue';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();

const CURVES: Array<[string, string]> = [
  ['bezier', 'Cubic Bezier (Catmull-Rom)'],
  ['bspline', 'Uniform B-Spline'],
  ['pchip', 'Monotone Spline (PCHIP)'],
  ['polyline', 'Polyline (Linear)'],
];
const H_LOCKED_TITLE = 'Horizontal frequency dragging is LOCKED (Hz positions protected). Click to unlock horizontal movement.';
const H_FREE_TITLE = 'Horizontal frequency dragging is UNLOCKED (free dragging between neighbors). Click to lock.';
const V_LOCKED_TITLE = 'Vertical gain dragging is LOCKED. Click to unlock gain adjustment.';
const V_FREE_TITLE = 'Vertical gain dragging is ENABLED. Click to lock gain.';

const gains = computed(() => (Array.isArray(props.s.gains) ? (props.s.gains as number[]) : []));
const count = computed(() => Number(props.s.bandCount) || (Array.isArray(props.s.gains) ? gains.value.length : 10));
const freqs = computed(() => {
  const f = props.s.frequencies;
  return Array.isArray(f) && f.length === count.value ? (f as number[]) : generateLogFrequencies(count.value);
});
const curveType = computed(() => (typeof props.s.curveType === 'string' && props.s.curveType ? props.s.curveType : 'bezier'));
const hLocked = computed(() => props.s.lockHorizontal !== false);
const vLocked = computed(() => Boolean(props.s.lockVertical));

const gainAt = (i: number): number => (gains.value[i] !== undefined ? gains.value[i] : 0);
const fmtGain = (g: number): string => `${g > 0 ? '+' : ''}${g.toFixed(1)}`;
const target = (ev: Event): HTMLInputElement => ev.target as HTMLInputElement;
const selectLater = (ev: Event): void => {
  const el = target(ev);
  window.setTimeout(() => el.select(), 10);
};

function rerenderBody(): void {
  popup.renderKey++;
}

function changeEqBandCount(raw: string | number): void {
  const newCount = Math.max(3, Math.min(32, parseInt(String(raw)) || 10));
  const oldGains = Array.isArray(props.s.gains) ? gains.value : [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
  const oldFreqs = Array.isArray(props.s.frequencies) ? (props.s.frequencies as number[]) : generateLogFrequencies(oldGains.length || 10);
  const newFreqs = generateLogFrequencies(newCount);
  props.s.bandCount = newCount;
  props.s.gains = resampleGains(oldFreqs, oldGains, newFreqs);
  props.s.frequencies = newFreqs;
  rerenderBody();
}

function resetEqFrequenciesToLog(): void {
  props.s.frequencies = generateLogFrequencies(count.value);
  rerenderBody();
}

function onFaderInput(i: number, raw: string): void {
  if (!Array.isArray(props.s.gains)) return;
  gains.value[i] = parseFloat(raw);
}

function onValKeydown(ev: KeyboardEvent, i: number): void {
  const el = target(ev);
  if (ev.key === 'Enter') el.blur();
  else if (ev.key === 'Escape') {
    el.value = fmtGain(gainAt(i));
    el.blur();
  }
}

function onValBlur(ev: Event, i: number): void {
  if (!Array.isArray(props.s.gains)) return;
  const el = target(ev);
  let numVal = parseFloat(el.value.trim().replace(/dB/i, '').replace(/,/g, '.'));
  if (isNaN(numVal)) numVal = gains.value[i] || 0;
  numVal = Math.max(-15, Math.min(15, Math.round(numVal * 10) / 10));
  gains.value[i] = numVal;
  el.value = fmtGain(numVal);
}

function onFreqKeydown(ev: KeyboardEvent, i: number): void {
  const el = target(ev);
  const f = props.s.frequencies as number[] | undefined;
  if (ev.key === 'Enter') el.blur();
  else if (ev.key === 'Escape' && f) {
    el.value = formatHz(f[i]);
    el.blur();
  }
}

function onFreqBlur(ev: Event, i: number): void {
  const f = props.s.frequencies as number[] | undefined;
  if (!Array.isArray(f)) return;
  const el = target(ev);
  const clamped = clampBandFrequency(f, i, parseHz(el.value));
  f[i] = clamped;
  el.value = formatHz(clamped);
}

function toggleH(): void {
  props.s.lockHorizontal = props.s.lockHorizontal === false;
}

function toggleV(): void {
  props.s.lockVertical = !props.s.lockVertical;
}
</script>

<template>
  <div class="ra-eq-box-wrap">
    <div class="ra-eq-top-controls-bar">
      <div class="ra-eq-title-info">
        <span class="ra-eq-main-title">
          <span>Graphic EQ &amp; RTA Spectrum</span>
          <HelpBtn k="eq_faders" />
        </span>
        <div class="ra-eq-band-count-group">
          <label class="ra-eq-band-label">Bands:</label>
          <input type="text" inputmode="numeric" pattern="[0-9]*" class="ra-eq-band-input" :value="count"
            title="Type number of EQ bands (3 to 32)"
            @focus="target($event).select()"
            @change="changeEqBandCount(target($event).value)"
            @keydown.enter="target($event).blur()">
          <div class="ra-eq-quick-chips">
            <button v-for="n in [7, 10, 15]" :key="n" class="ra-eq-chip-btn" :class="{ 'is-active': count === n }" @click="changeEqBandCount(n)">{{ n }}</button>
          </div>
        </div>
      </div>

      <div class="ra-eq-top-actions">
        <template v-if="adv">
          <div class="ra-eq-curve-select-wrap">
            <label class="ra-eq-curve-label" title="Interpolation curve algorithm between EQ band points">Curve:</label>
            <select class="ra-eq-curve-select" @change="s.curveType = target($event).value">
              <option v-for="c in CURVES" :key="c[0]" :value="c[0]" :selected="curveType === c[0]">{{ c[1] }}</option>
            </select>
          </div>
          <div class="ra-eq-lock-group">
            <button id="btn-eq-lock-freq" class="ra-eq-toggle-btn" :class="hLocked ? 'ra-locked' : 'ra-unlocked'"
              :title="hLocked ? H_LOCKED_TITLE : H_FREE_TITLE" @click="toggleH">
              {{ hLocked ? '🔒 Lock Freq (↔)' : '🔓 Free Freq (↔)' }}
            </button>
            <button id="btn-eq-lock-gain" class="ra-eq-toggle-btn" :class="{ 'ra-locked': vLocked }"
              :title="vLocked ? V_LOCKED_TITLE : V_FREE_TITLE" @click="toggleV">
              {{ vLocked ? '🔒 Lock Gain (↕)' : '↕ Gain Free' }}
            </button>
          </div>
          <button class="ra-btn-adv-reset-log" title="Reset all band frequencies to standard logarithmic octave distribution" @click="resetEqFrequenciesToLog">
            ↺ Reset Spacing
          </button>
        </template>
        <template v-else>
          <div class="ra-eq-lock-group">
            <span class="ra-eq-toggle-status-badge" title="Basic Mode: Frequencies are fixed at standard logarithmic intervals. Switch to Advanced Mode to drag or customize frequencies.">
              🔒 Freq Fixed (Log)
            </span>
            <button id="btn-eq-lock-gain" class="ra-eq-toggle-btn" :class="{ 'ra-locked': vLocked }"
              :title="vLocked ? V_LOCKED_TITLE : V_FREE_TITLE" @click="toggleV">
              {{ vLocked ? '🔒 Lock Gain (↕)' : '↕ Gain Free' }}
            </button>
          </div>
          <div style="display:flex; align-items:center; gap:8px; font-size:10px;">
            <span style="color:#7892b4; font-weight:600;">Post-EQ Live Spectrum</span>
          </div>
        </template>
      </div>
    </div>

    <EqCanvas :s="s" :adv="adv" />

    <div class="ra-eq-faders-row">
      <div v-for="(f, i) in freqs" :key="i" class="ra-fader-col">
        <span :id="`eq-badge-${i}`" class="ra-fader-filter-badge"
          :class="{ 'ra-badge-lp': gainAt(i) <= -15, 'ra-badge-hp': gainAt(i) >= 15 }">{{ gainAt(i) <= -15 ? 'LP' : gainAt(i) >= 15 ? 'HP' : '' }}</span>
        <input :id="`eq-slider-${i}`" type="range" class="ra-fader-slider-v"
          :class="{ 'is-extreme-low': gainAt(i) <= -15, 'is-extreme-high': gainAt(i) >= 15 }"
          min="-15" max="15" step="0.1" :value="gainAt(i)" @input="onFaderInput(i, target($event).value)">
        <input :id="`eq-val-${i}`" type="text" class="ra-fader-val-input" :class="{ 'ra-val-extreme': Math.abs(gainAt(i)) >= 15 }"
          :value="fmtGain(gainAt(i))" title="Click to type exact dB value (-15 to +15)"
          @focus="selectLater" @blur="onValBlur($event, i)" @keydown="onValKeydown($event, i)">
        <input v-if="adv" type="text" class="ra-fader-freq-input" :class="{ 'ra-lbl-extreme': Math.abs(gainAt(i)) >= 15 }" :value="formatHz(f)"
          title="Advanced Mode: Click to type exact frequency in Hz or kHz (e.g. 80Hz, 1.2k)"
          @focus="selectLater" @blur="onFreqBlur($event, i)" @keydown="onFreqKeydown($event, i)">
        <span v-else class="ra-fader-lbl" :class="{ 'ra-lbl-extreme': Math.abs(gainAt(i)) >= 15 }" :title="`${f} Hz`">{{ formatHz(f) }}</span>
      </div>
    </div>
  </div>
</template>
