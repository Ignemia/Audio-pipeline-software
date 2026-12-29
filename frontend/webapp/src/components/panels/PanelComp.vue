<script setup lang="ts">
import { computed } from 'vue';
import { COMP_TARGET_VOL_CHOICES } from '../../constants/basicChoices';
import { CompressorUiConstants } from '../../constants/compressorUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { CompressorMacroUiMapper } from '../../workstation/compressorMacroUiMapper';
import { whisperWord, yellWord } from '../../workstation/compressorWords';
import { WHISPER_MARKS, YELL_MARKS } from '../../workstation/sliderScales';
import { deriveCompSimpleFromDsp, handleCompMacro } from '../../workstation/compressorDialog';
import { settingsOf } from '../../workstation/nodeSettings';
import { applyPopupToggle } from '../../workstation/wsPopup';
import CompLiveCard from './CompLiveCard.vue';
import CompNormalizerCard from './CompNormalizerCard.vue';
import ChipLabel from './ChipLabel.vue';
import SliderScale from './SliderScale.vue';
import ParamChoice from './ParamChoice.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import { signedText } from '../../workstation/minusSign';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('comp', props.nodeState));
deriveCompSimpleFromDsp(props.nodeState);

const whisperBoost = computed(() => settings.value.whisperBoost);
const yellTame = computed(() => settings.value.yellTame);
const targetVolume = computed(() => settings.value.targetVol);
/** The ratio in use; a preset stores another one for Advanced. */
const runningRatio = computed(() => num(CompressorMacroUiMapper.running(props.nodeState).ratio));
const detMode = computed(() => (settings.value.detectMode === CompressorUiConstants.DETECT_MODE_PEAK ? CompressorUiConstants.DETECT_MODE_PEAK : CompressorUiConstants.DETECT_MODE_RMS));
</script>

<template>
  <div v-if="!adv" class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live>
        <CompNormalizerCard :target-volume="targetVolume" />
      </template>
      <template #main>
        <ParamSlider :slider="{
          id: 'val-comp-wb', label: 'Boost Whispers (Quiet Speech)', help: 'comp_whisper_boost', value: whisperBoost,
          min: CompressorUiConstants.MIN_WHISPER_BOOST_DB, max: CompressorUiConstants.MAX_WHISPER_BOOST_DB,
          step: 0.5, text: `+${whisperBoost.toFixed(1)} dB (${whisperWord(whisperBoost)})`, isTextBelow: true
        }" @change="handleCompMacro('whisperBoost', $event)">
          <SliderScale :marks="WHISPER_MARKS" />
        </ParamSlider>
        <ParamSlider :slider="{
          id: 'val-comp-yt', label: 'Limit Yells (Ear Saver)', help: 'comp_yell_tame', value: yellTame,
          min: CompressorUiConstants.MIN_YELL_TAME_PCT, max: CompressorUiConstants.MAX_YELL_TAME_PCT, step: 5,
          text: `${runningRatio.toFixed(1)}:1 (${yellWord(yellTame)})`,
          spokenText: `${runningRatio.toFixed(1)} to 1`, isTextBelow: true
        }" @change="handleCompMacro('yellTame', $event)">
          <SliderScale :marks="YELL_MARKS" />
        </ParamSlider>
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-comp-tv', inputId: 'slider-comp-tv', label: 'Target Output Volume (What Others Hear)',
          help: 'comp_target_vol', value: targetVolume, min: CompressorUiConstants.MIN_TARGET_VOL_DB,
          max: CompressorUiConstants.MAX_TARGET_VOL_DB, step: 0.5, text: `${signedText(targetVolume)} dB`
        }" @change="handleCompMacro('targetVol', $event)">
          <div class="ra-target-vol-pills" role="group" aria-label="Target Output Volume (What Others Hear)">
            <button
              v-for="p in COMP_TARGET_VOL_CHOICES"
              :key="p.value"
              type="button"
              class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-two-line"
              :class="{ 'is-active': targetVolume === p.value }" :aria-pressed="targetVolume === p.value"
              :data-val="p.value"
              @click="handleCompMacro('targetVol', p.value)"
            ><ChipLabel :text="p.label" /></button>
          </div>
        </ParamSlider>
      </template>
    </SubTabs>
  </div>

  <div v-else class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live><CompLiveCard /></template>
      <template #levels>
        <ParamSlider :slider="{
          id: 'val-comp-thresh', label: 'Threshold', help: 'comp_thresh', value: settings.thresh,
          min: CompressorUiConstants.MIN_THRESH_DB, max: CompressorUiConstants.MAX_THRESH_DB, step: 0.1,
          text: `${settings.thresh.toFixed(1)} dB`
        }" @change="nodeState.thresh = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-ratio', label: 'Ratio', help: 'comp_ratio', value: settings.ratio,
          min: CompressorUiConstants.MIN_RATIO, max: CompressorUiConstants.MAX_RATIO, step: 0.1,
          text: `${settings.ratio.toFixed(1)} : 1`
        }" @change="nodeState.ratio = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-knee', label: 'Soft Knee Width', help: 'comp_knee', value: settings.knee,
          min: CompressorUiConstants.MIN_KNEE_DB, max: CompressorUiConstants.MAX_KNEE_DB, step: 0.5,
          text: `${settings.knee.toFixed(1)} dB`
        }" @change="nodeState.knee = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-mk', label: 'Makeup Gain', help: 'comp_makeup', value: settings.makeup,
          min: CompressorUiConstants.MIN_MAKEUP_DB, max: CompressorUiConstants.MAX_MAKEUP_DB, step: 0.5,
          text: `${signedText(settings.makeup)} dB`
        }" @change="nodeState.makeup = $event" />
      </template>
      <template #timing>
        <ParamSlider :slider="{
          id: 'val-comp-att', label: 'Attack Time', help: 'comp_attack', value: settings.attack,
          min: CompressorUiConstants.MIN_ATTACK_MS, max: CompressorUiConstants.MAX_ATTACK_MS, step: 0.5,
          text: `${settings.attack.toFixed(1)} ms`
        }" @change="nodeState.attack = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-rel', label: 'Release Time', help: 'comp_release', value: settings.release,
          min: CompressorUiConstants.MIN_RELEASE_MS, max: CompressorUiConstants.MAX_RELEASE_MS, step: 5,
          text: `${settings.release} ms`
        }" @change="nodeState.release = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-la', label: 'Lookahead Buffer', help: 'comp_lookahead',
          value: settings.lookahead,
          min: CompressorUiConstants.MIN_LOOKAHEAD_MS, max: CompressorUiConstants.MAX_LOOKAHEAD_MS, step: 0.5,
          text: `${settings.lookahead.toFixed(1)} ms`
        }" @change="nodeState.lookahead = $event" />
        <ParamChoice label="Adaptive Release (PDR)" help="comp_auto_release"
          :text="settings.autoRelease ? 'On (Program-Dependent)' : 'Off (Manual)'" is-text-below
          :options="[{ value: true, label: 'On (Adaptive)' }, { value: false, label: 'Off (Fixed)' }]"
          :value="settings.autoRelease" @change="applyPopupToggle('autoRelease', $event)" />
      </template>
      <template #detection>
        <ParamChoice label="Level Detector Mode" help="comp_detect_mode" :text="detMode"
          :options="[{ value: CompressorUiConstants.DETECT_MODE_RMS, label: 'RMS Envelope (Vocal Smooth)' }, { value: CompressorUiConstants.DETECT_MODE_PEAK, label: 'Peak Detector (Transient Fast)' }]"
          :value="detMode" @change="applyPopupToggle('detectMode', $event)" />
        <ParamSlider :slider="{
          id: 'val-comp-rms-win', label: 'RMS Integration Window', help: 'comp_rms_window',
          value: settings.rmsWindowMs,
          min: CompressorUiConstants.MIN_RMS_WINDOW_MS, max: CompressorUiConstants.MAX_RMS_WINDOW_MS, step: 0.5,
          text: `${settings.rmsWindowMs.toFixed(1)} ms`
        }" @change="nodeState.rmsWindowMs = $event" />
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-comp-sc-hpf', label: 'Sidechain High-Pass', help: 'comp_sc_hpf',
          value: settings.sidechainHpfHz,
          min: CompressorUiConstants.MIN_SIDECHAIN_HPF_HZ, max: CompressorUiConstants.MAX_SIDECHAIN_HPF_HZ, step: 5,
          text: `${Math.round(settings.sidechainHpfHz)} Hz`
        }" @change="nodeState.sidechainHpfHz = $event" />
      </template>
    </SubTabs>
  </div>
</template>
