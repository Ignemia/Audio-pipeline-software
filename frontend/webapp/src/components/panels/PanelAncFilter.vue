<script setup lang="ts">
import { ref } from 'vue';
import { ANC_FILTER_BANDS } from '../../constants/ancChoices';
import { AncUiConstants } from '../../constants/ancUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';
import { signedText } from '../../workstation/minusSign';
import { inputValue } from '../../workstation/inputEvents';
import { numberOr } from '../../workstation/apiValues';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
const alpha = ref(1.4);
/** A node value as a text; empty without one. */
const str = (v: unknown): string => String(v ?? '');

/** The strength also sets how deep the filter cuts. */
function onStrength(ev: Event): void {
  props.nodeState.strength = parseInt(inputValue(ev));
  props.nodeState.depthDb = -(Number(inputValue(ev)) * 0.25).toFixed(1);
}
</script>

<template>
  <div class="ra-param-grid">
    <div class="ra-anc-diagram-card">
      <div class="ra-anc-diagram-flow">
        <div class="ra-anc-flow-in ra-main-in">
          <span class="ra-anc-flow-badge">{{ adv ? 'CH 1' : 'INPUT 1' }}</span>
          <span class="ra-anc-flow-title">{{ adv ? 'Primary Vocal' : 'Main Mic' }}</span>
          <span class="ra-anc-flow-desc">{{ adv ? 'x(t) Signal' : 'Voice + Room Noise' }}</span>
        </div>
        <div class="ra-anc-flow-math">−</div>
        <div class="ra-anc-flow-in ra-anc-in">
          <span class="ra-anc-flow-badge">{{ adv ? 'CH 2' : 'INPUT 2' }}</span>
          <span class="ra-anc-flow-title">{{ adv ? 'Noise Reference' : 'ANC Aux Mic' }}</span>
          <span class="ra-anc-flow-desc">{{ adv ? 'd(t) Signal' : 'Ambient Noise Reference' }}</span>
        </div>
        <div class="ra-anc-flow-math">=</div>
        <div class="ra-anc-flow-out">
          <span class="ra-anc-flow-badge">{{ adv ? 'RES' : 'OUTPUT' }}</span>
          <span class="ra-anc-flow-title">{{ adv ? 'Cleaned Error e(t)' : 'Subtracted Vocal' }}</span>
          <span class="ra-anc-flow-desc">{{ adv ? 'y(t) = x(t) - W^T d(t)' : 'Acoustically Cleaned Voice' }}</span>
        </div>
      </div>
    </div>

    <SubTabs v-if="!adv" :type="type" :adv="adv">
      <template #cancellation>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Active Cancellation Depth (Strength)</span><HelpBtn help-key="anc_filter_strength" /></span>
            <span id="val-anc-depth" class="ra-param-val">{{ nodeState.strength }}% ({{ numberOr(nodeState.depthDb).toFixed(1) }} dB)</span>
          </div>
          <input type="range" aria-label="Active Cancellation Depth (Strength)" class="ra-param-slider" v-bind="AncUiConstants.STRENGTH_SLIDER" :value="nodeState.strength" @input="onStrength">
          <div class="ra-param-scale">
            <span>Subtle (-6 dB)</span>
            <span>Balanced (-18 dB)</span>
            <span>Maximum (-25 dB)</span>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Cancellation Frequency Range</span><HelpBtn help-key="anc_band" /></span>
          </div>
          <select v-select-face aria-label="Cancellation Frequency Range" class="ra-form-select" @change="nodeState.filterBand = inputValue($event)">
            <option v-for="band in ANC_FILTER_BANDS" :key="band.value" :value="band.value" :selected="str(nodeState.filterBand).includes(band.match)">{{ band.label }}</option>
          </select>
        </div>
      </template>
      <template #alignment>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Fine Phase Alignment</span><HelpBtn help-key="anc_filter_phase" /></span>
            <span id="val-anc-phase" class="ra-param-val">{{ signedText(numberOr(nodeState.phaseAlign)) }} ms</span>
          </div>
          <input type="range" aria-label="Fine Phase Alignment" class="ra-param-slider" v-bind="AncUiConstants.PHASE_ALIGN_SLIDER" :value="nodeState.phaseAlign" @input="nodeState.phaseAlign = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Voice Bleed Protection</span><HelpBtn help-key="anc_filter_leak" /></span>
            <span id="val-anc-leak" class="ra-param-val">{{ nodeState.leakProtect }}%</span>
          </div>
          <input type="range" aria-label="Voice Bleed Protection" class="ra-param-slider" v-bind="AncUiConstants.LEAK_PROTECT_SLIDER" :value="nodeState.leakProtect" @input="nodeState.leakProtect = parseInt(inputValue($event))">
        </div>
      </template>
    </SubTabs>
    <SubTabs v-else :type="type" :adv="adv">
      <template #algorithm>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Algorithm Architecture</span><HelpBtn help-key="anc_algorithm" /></span>
          </div>
          <select v-select-face aria-label="Adaptive Algorithm Architecture" class="ra-form-select" @change="nodeState.algorithm = inputValue($event)">
            <option value="NLMS" selected>Normalized LMS (NLMS) — Low CPU</option>
            <option value="APF">Affine Projection Filter (APF) — Faster Convergence</option>
            <option value="RLS">Recursive Least Squares (RLS) — Studio Precision</option>
          </select>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Filter Order / Taps</span><HelpBtn help-key="anc_order" /></span>
          </div>
          <select v-select-face aria-label="Adaptive Filter Order / Taps" class="ra-form-select" @change="nodeState.filterOrder = inputValue($event)">
            <option value="64 Taps">64 Taps (Low Latency / 1.3 ms)</option>
            <option value="128 Taps (NLMS)" :selected="str(nodeState.filterOrder).includes('128')">128 Taps (Standard Balance / 2.6 ms)</option>
            <option value="256 Taps">256 Taps (Deep Room Modeling / 5.3 ms)</option>
          </select>
        </div>
      </template>
      <template #tuning>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Learning Step Size (&mu;)</span><HelpBtn help-key="anc_step" /></span>
            <span id="val-anc-mu" class="ra-param-val">{{ numberOr(nodeState.muStep).toFixed(3) }}</span>
          </div>
          <input type="range" aria-label="Learning Step Size (&mu;)" class="ra-param-slider" v-bind="AncUiConstants.MU_STEP_SLIDER" :value="nodeState.muStep" @input="nodeState.muStep = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Spectral Oversubtraction (&alpha;)</span><HelpBtn help-key="anc_oversubtraction" /></span>
            <span id="val-anc-alpha" class="ra-param-val">{{ alpha.toFixed(2) }}</span>
          </div>
          <input type="range" aria-label="Spectral Oversubtraction (&alpha;)" class="ra-param-slider" v-bind="AncUiConstants.ALPHA_SLIDER" value="1.40" @input="alpha = parseFloat(inputValue($event))">
        </div>
      </template>
    </SubTabs>
  </div>
</template>
