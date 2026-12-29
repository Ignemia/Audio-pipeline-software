<script setup lang="ts">
import { computed } from 'vue';
import { DEFAULT_CURVE_TYPE, EQ_CURVE_CHOICES, isEqCurveType } from '../../constants/eqCurveTypes';
import { SELECT_AFTER_FOCUS_MS } from '../../constants/canvasConstants';
import { BAND_COUNT_CHOICES, DEFAULT_BANDS, EQ_MAX_DB, MAX_BANDS, MIN_BANDS } from '../../constants/eqLimits';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { gainTag, gainTagTitle, snapGain } from '../../workstation/eqGeometry';
import { bandFrequencies, bandLists, clampBandFrequency, formatHz, spokenHz, typedBandCount, typedFrequency } from '../../workstation/eqMath';
import { settingsOf } from '../../workstation/nodeSettings';
import { onPopupBodyMutated } from '../../workstation/wsPopup';
import { redrawPopup } from '../../workstation/wsState';
import RaEqCanvas from './RaEqCanvas.vue';
import RaHelpBtn from './RaHelpBtn.vue';
import { signedText } from '../../workstation/minusSign';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('eq', props.nodeState));

const BAND_COUNT_TITLE = `Type number of EQ bands (${MIN_BANDS} to ${MAX_BANDS})`;
const GAIN_TITLE = `Click to type exact dB value (-${EQ_MAX_DB} to +${EQ_MAX_DB})`;
const H_LOCKED_TITLE = 'Horizontal frequency dragging is LOCKED (Hz positions protected). Click to unlock horizontal movement.';
const H_FREE_TITLE = 'Horizontal frequency dragging is UNLOCKED (free dragging between neighbors). Click to lock.';
const V_LOCKED_TITLE = 'Vertical gain dragging is LOCKED. Click to unlock gain adjustment.';
const V_FREE_TITLE = 'Vertical gain dragging is ENABLED. Click to lock gain.';

const gains = computed(() => (Array.isArray(props.nodeState.gains) ? (props.nodeState.gains as number[]) : []));
const count = computed(() => Number(props.nodeState.bandCount) || (Array.isArray(props.nodeState.gains) ? gains.value.length : DEFAULT_BANDS));
const freqs = computed(() => {
  const saved = props.nodeState.frequencies;
  return Array.isArray(saved) && saved.length === count.value ? (saved as number[]) : bandFrequencies(count.value);
});
const curveType = computed(() => (isEqCurveType(settings.value.curveType) ? settings.value.curveType : DEFAULT_CURVE_TYPE));
const hLocked = computed(() => settings.value.lockHorizontal);
const vLocked = computed(() => settings.value.lockVertical);

/** The gain of a band; 0 when it has none. */
const gainAt = (i: number): number => (gains.value[i] !== undefined ? gains.value[i] : 0);
/** The input an event came from. */
const target = (ev: Event): HTMLInputElement => ev.target as HTMLInputElement;
/** Select the whole text once the focus has settled. */
const selectLater = (ev: Event): void => {
  const el = target(ev);
  window.setTimeout(() => el.select(), SELECT_AFTER_FOCUS_MS);
};

/** Draw the dialog again after the bands changed. */
function rerenderBody(): void {
  redrawPopup();
  onPopupBodyMutated();
}

/** Keep the curve with another number of bands; a typing slip leaves the curve as it is. */
function changeEqBandCount(raw: string | number): void {
  const wanted = typedBandCount(raw);
  if (wanted !== null) Object.assign(props.nodeState, bandLists(freqs.value, gains.value, wanted));
  rerenderBody(); // the field shows the count in use again
}

/** Space the bands evenly again. */
function resetEqFrequenciesToLog(): void {
  props.nodeState.frequencies = bandFrequencies(count.value);
  rerenderBody();
}

/** A fader moved. */
function onFaderInput(i: number, raw: string): void {
  if (!Array.isArray(props.nodeState.gains)) return;
  gains.value[i] = parseFloat(raw);
}

/** Enter takes the typed gain over, Escape puts the old one back. */
function onValKeydown(ev: KeyboardEvent, i: number): void {
  const el = target(ev);
  if (ev.key === 'Enter') el.blur();
  else if (ev.key === 'Escape') {
    ev.stopPropagation();
    ev.preventDefault();
    el.value = signedText(gainAt(i));
    el.blur();
  }
}

/** Read the typed gain and set the band to it. */
function onValBlur(ev: Event, i: number): void {
  if (!Array.isArray(props.nodeState.gains)) return;
  const el = target(ev);
  let numVal = parseFloat(el.value.trim().replace(/dB/i, '').replace(/,/g, '.'));
  if (isNaN(numVal)) numVal = gains.value[i] || 0;
  numVal = snapGain(numVal);
  gains.value[i] = numVal;
  el.value = signedText(numVal);
  onPopupBodyMutated();
}

/** Enter takes the typed frequency over, Escape puts the old one back. */
function onFreqKeydown(ev: KeyboardEvent, i: number): void {
  const el = target(ev);
  const frequencies = props.nodeState.frequencies as number[] | undefined;
  if (ev.key === 'Enter') el.blur();
  else if (ev.key === 'Escape') {
    ev.stopPropagation();
    ev.preventDefault();
    if (frequencies) el.value = formatHz(frequencies[i]);
    el.blur();
  }
}

/** Read the typed frequency and move the band to it. */
function onFreqBlur(ev: Event, i: number): void {
  const frequencies = props.nodeState.frequencies as number[] | undefined;
  if (!Array.isArray(frequencies)) return;
  const el = target(ev);
  const clamped = clampBandFrequency(frequencies, i, typedFrequency(frequencies[i], el.value));
  frequencies[i] = clamped;
  el.value = formatHz(clamped);
  onPopupBodyMutated();
}

/** Lock or unlock dragging sideways. */
function toggleH(): void {
  props.nodeState.lockHorizontal = !hLocked.value;
}

/** Lock or unlock dragging up and down. */
function toggleV(): void {
  props.nodeState.lockVertical = !vLocked.value;
}
</script>

<template>
  <div class="ra-eq-box-wrap">
    <div class="ra-eq-top-controls-bar">
      <div class="ra-eq-title-info">
        <span class="ra-eq-main-title">
          <span>Graphic EQ</span>
          <RaHelpBtn help-key="eq_faders" />
        </span>
        <div class="ra-eq-band-count-group">
          <label class="ra-eq-band-label" for="ra-eq-band-count">Bands:</label>
          <input id="ra-eq-band-count" type="text" inputmode="numeric" pattern="[0-9]*" class="ra-eq-band-input" :value="count"
            :title="BAND_COUNT_TITLE"
            @focus="target($event).select()"
            @change="changeEqBandCount(target($event).value)"
            @keydown.enter="target($event).blur()">
          <div class="ra-eq-quick-chips" role="group" aria-label="Number of bands">
            <button v-for="n in BAND_COUNT_CHOICES" :key="n" type="button" class="ra-eq-chip-btn" :class="{ 'is-active': count === n }" :aria-pressed="count === n" @click="changeEqBandCount(n)">{{ n }}</button>
          </div>
        </div>
      </div>

      <div class="ra-eq-top-actions">
        <template v-if="adv">
          <div class="ra-eq-curve-select-wrap">
            <label class="ra-eq-curve-label" for="ra-eq-curve-select" title="Interpolation curve algorithm between EQ band points">Curve:</label>
            <select v-select-face id="ra-eq-curve-select" class="ra-eq-curve-select" :value="curveType" @change="nodeState.curveType = target($event).value">
              <option v-for="c in EQ_CURVE_CHOICES" :key="c.value" :value="c.value">{{ c.label }}</option>
            </select>
          </div>
          <div class="ra-eq-lock-group">
            <button id="ra-btn-eq-lock-freq" type="button" class="ra-eq-toggle-btn" :class="hLocked ? 'is-locked' : 'is-unlocked'" :aria-pressed="hLocked"
              :title="hLocked ? H_LOCKED_TITLE : H_FREE_TITLE" @click="toggleH">
              Lock frequency
            </button>
            <button id="ra-btn-eq-lock-gain" type="button" class="ra-eq-toggle-btn" :class="{ 'is-locked': vLocked }" :aria-pressed="vLocked"
              :title="vLocked ? V_LOCKED_TITLE : V_FREE_TITLE" @click="toggleV">
              Lock gain
            </button>
          </div>
          <button type="button" class="ra-btn-adv-reset-log" title="Reset all band frequencies to standard logarithmic octave distribution" @click="resetEqFrequenciesToLog">
            ↺ Reset Spacing
          </button>
        </template>
        <template v-else>
          <div class="ra-eq-lock-group">
            <span class="ra-eq-toggle-status-badge" title="Basic Mode: Frequencies are fixed at standard logarithmic intervals. Switch to Advanced Mode to drag or customize frequencies.">
              Freq Fixed (Log)
            </span>
            <button id="ra-btn-eq-lock-gain" type="button" class="ra-eq-toggle-btn" :class="{ 'is-locked': vLocked }" :aria-pressed="vLocked"
              :title="vLocked ? V_LOCKED_TITLE : V_FREE_TITLE" @click="toggleV">
              Lock gain
            </button>
          </div>
        </template>
      </div>
    </div>

    <RaEqCanvas :node-state="nodeState" :adv="adv" />

    <label class="ra-eq-band-label">
      Output gain
      <input type="range" class="ra-eq-output-slider" :min="-EQ_MAX_DB" :max="EQ_MAX_DB" step="0.1" :value="settings.outGain"
        aria-label="Output gain" :aria-valuetext="`${signedText(settings.outGain)} dB`"
        @input="nodeState.outGain = Number(target($event).value)">
      {{ signedText(settings.outGain) }} dB
    </label>

    <div class="ra-eq-faders-row">
      <div v-for="(frequency, i) in freqs" :key="i" class="ra-fader-col" :class="{ 'is-extreme': gainTag(gains, i) }">
        <span :id="`ra-eq-badge-${i}`" class="ra-fader-filter-badge"
          :class="{ 'ra-badge-lp': gainTag(gains, i) }" :title="gainTagTitle(gains, i)">{{ gainTag(gains, i) ?? '' }}</span>
        <input :id="`ra-eq-slider-${i}`" type="range" class="ra-fader-slider-v"
          :class="{ 'is-extreme-low': gainTag(gains, i) }"
          :min="-EQ_MAX_DB" :max="EQ_MAX_DB" step="0.1" :value="gainAt(i)"
          :aria-label="`${spokenHz(frequency)} gain`" :aria-valuetext="`${signedText(gainAt(i))} dB`" @input="onFaderInput(i, target($event).value)">
        <input :id="`ra-eq-val-${i}`" type="text" class="ra-fader-val-input" :class="{ 'is-val-extreme': gainTag(gains, i) }"
          :value="signedText(gainAt(i))" :aria-label="`${spokenHz(frequency)} gain in dB`" :title="GAIN_TITLE"
          @focus="selectLater" @blur="onValBlur($event, i)" @keydown="onValKeydown($event, i)">
        <input v-if="adv" type="text" class="ra-fader-freq-input" :class="{ 'is-lbl-extreme': gainTag(gains, i) }" :value="formatHz(frequency)" :aria-label="`Frequency of the ${spokenHz(frequency)} band`"
          title="Advanced Mode: Click to type exact frequency in Hz or kHz (e.g. 80Hz, 1.2k)"
          @focus="selectLater" @blur="onFreqBlur($event, i)" @keydown="onFreqKeydown($event, i)">
        <span v-else class="ra-fader-lbl" :class="{ 'is-lbl-extreme': gainTag(gains, i) }" :title="`${frequency} Hz`">{{ formatHz(frequency) }}</span>
      </div>
    </div>
  </div>
</template>
