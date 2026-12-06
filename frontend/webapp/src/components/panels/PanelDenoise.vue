<script setup lang="ts">
import { computed } from 'vue';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { handleDenoiseModelChange } from '../../workstation/wsPopup';
import { globalState } from '../../workstation/wsState';
import HelpBtn from './HelpBtn.vue';
import {
  engineHint, hopOptions, HW_BANNERS, includesMatchIndex, MODEL_OPTIONS, precisionOptions, SAMPLE_LENGTH_OPTIONS,
  type HwTier,
} from './denoiseCopy';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;

const tier = computed<HwTier>(() => {
  const t = globalState.hardwareTier;
  return t === 'mid' || t === 'budget' ? t : 'high';
});
const banner = computed(() => HW_BANNERS[tier.value]);
const models = computed(() => MODEL_OPTIONS[tier.value]);
const hint = computed(() => engineHint(props.s.model, tier.value));
const precision = computed(() => precisionOptions(tier.value));
const hops = computed(() => hopOptions(tier.value));
const hopIdx = computed(() => includesMatchIndex(props.s.hopSize, hops.value));
const sampleIdx = computed(() => includesMatchIndex(props.s.sampleLength, SAMPLE_LENGTH_OPTIONS));
const vad = computed(() => Number(props.s.vadThresh ?? 0.5));
</script>

<template>
  <div class="ra-param-grid">
    <div class="ra-denoise-hw-advisory-card">
      <div class="ra-denoise-hw-banner" :class="`ra-banner-${tier}`">
        <div class="ra-hw-banner-icon">{{ banner.icon }}</div>
        <div class="ra-hw-banner-body">
          <div class="ra-hw-banner-title">
            <span>{{ banner.title }}</span>
            <span class="ra-hw-tag" :class="banner.tagClass">{{ banner.tagLabel }}</span>
          </div>
          <div class="ra-hw-banner-desc">
            <template v-for="(seg, i) in banner.desc" :key="i"><strong v-if="seg.b">{{ seg.t }}</strong><template v-else>{{ seg.t }}</template></template>
          </div>
        </div>
      </div>
    </div>

    <template v-if="!adv">
      <div class="ra-param-card" style="grid-column: span 2;">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Background Noise Removal Engine</span><HelpBtn k="denoise_model" /></span>
        </div>
        <select id="denoise-engine-select" class="ra-form-select" @change="handleDenoiseModelChange(val($event))">
          <option v-for="o in models" :key="o.value" :value="o.value" :selected="s.model === o.value">{{ o.label }}</option>
        </select>
        <div id="denoise-engine-hint" class="ra-denoise-engine-hint">
          <template v-for="(seg, i) in hint" :key="i"><strong v-if="seg.b">{{ seg.t }}</strong><template v-else>{{ seg.t }}</template></template>
        </div>
      </div>
      <div class="ra-param-card" style="grid-column: span 2;">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Noise Suppression Strength</span><HelpBtn k="denoise_limit" /></span>
          <span id="val-denoise-lim" class="ra-param-val">{{ s.limit }} dB</span>
        </div>
        <input type="range" class="ra-param-slider" min="12" max="45" step="1" :value="s.limit" @input="s.limit = parseInt(val($event))">
        <div style="display:flex; justify-content:space-between; font-size:9.5px; color:var(--text-dim); margin-top:4px;">
          <span>Subtle (12 dB)</span>
          <span>Balanced (28 dB)</span>
          <span>Maximum (45 dB)</span>
        </div>
      </div>
    </template>

    <template v-else>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>AI Model Architecture</span><HelpBtn k="denoise_model" /></span>
        </div>
        <select id="denoise-engine-select" class="ra-form-select" @change="handleDenoiseModelChange(val($event))">
          <option v-for="o in models" :key="o.value" :value="o.value" :selected="s.model === o.value">{{ o.label }}</option>
        </select>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Sampling Quality / Precision</span><HelpBtn k="denoise_quality" /></span>
        </div>
        <select class="ra-form-select" @change="s.quality = val($event)">
          <option v-for="o in precision" :key="o.value" :value="o.value" :selected="s.quality === o.value">{{ o.label }}</option>
        </select>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Inference Chunk / Hop Size</span><HelpBtn k="denoise_hop" /></span>
        </div>
        <select class="ra-form-select" @change="s.hopSize = val($event)">
          <option v-for="(o, i) in hops" :key="o.value" :value="o.value" :selected="i === hopIdx">{{ o.label }}</option>
        </select>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Noise Profiler Sample Length</span><HelpBtn k="denoise_sample_len" /></span>
        </div>
        <select class="ra-form-select" @change="s.sampleLength = val($event)">
          <option v-for="(o, i) in SAMPLE_LENGTH_OPTIONS" :key="o.value" :value="o.value" :selected="i === sampleIdx">{{ o.label }}</option>
        </select>
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>VAD Speech Threshold</span><HelpBtn k="denoise_vad" /></span>
          <span id="val-vad" class="ra-param-val">{{ vad.toFixed(2) }}</span>
        </div>
        <input type="range" class="ra-param-slider" min="0.1" max="0.9" step="0.05" :value="vad" @input="s.vadThresh = parseFloat(val($event))">
      </div>
      <div class="ra-param-card">
        <div class="ra-param-label-row">
          <span class="ra-param-name-wrap"><span>Max Suppression Limit</span><HelpBtn k="denoise_limit" /></span>
          <span id="val-denoise-lim" class="ra-param-val">{{ s.limit }} dB</span>
        </div>
        <input type="range" class="ra-param-slider" min="6" max="60" step="1" :value="s.limit" @input="s.limit = parseInt(val($event))">
      </div>
      <div class="ra-param-card" style="grid-column: span 2;">
        <div id="denoise-engine-hint" class="ra-denoise-engine-hint">
          <template v-for="(seg, i) in hint" :key="i"><strong v-if="seg.b">{{ seg.t }}</strong><template v-else>{{ seg.t }}</template></template>
        </div>
      </div>
    </template>
  </div>
</template>
