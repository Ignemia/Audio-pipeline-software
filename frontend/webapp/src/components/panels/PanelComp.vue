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
import { applyPopupToggle } from '../../workstation/wsPopup';
import CompLiveCard from './CompLiveCard.vue';
import CompNormalizerCard from './CompNormalizerCard.vue';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';
import SliderScale from './SliderScale.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import { signedText } from '../../workstation/minusSign';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
deriveCompSimpleFromDsp(props.nodeState);

const whisperBoost = computed(() => num(props.nodeState.whisperBoost, CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB));
const yellTame = computed(() => num(props.nodeState.yellTame, CompressorUiConstants.DEFAULT_YELL_TAME_PCT));
const targetVolume = computed(() => num(props.nodeState.targetVol, CompressorUiConstants.DEFAULT_TARGET_VOL_DB));
/** The ratio in use; a preset stores another one for Advanced. */
const runningRatio = computed(() => num(CompressorMacroUiMapper.running(props.nodeState).ratio));
const detMode = computed(() => (props.nodeState.detectMode === CompressorUiConstants.DETECT_MODE_PEAK ? CompressorUiConstants.DETECT_MODE_PEAK : CompressorUiConstants.DETECT_MODE_RMS));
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
          id: 'val-comp-thresh', label: 'Threshold', help: 'comp_thresh', value: num(nodeState.thresh),
          min: CompressorUiConstants.MIN_THRESH_DB, max: CompressorUiConstants.MAX_THRESH_DB, step: 0.1,
          text: `${num(nodeState.thresh).toFixed(1)} dB`
        }" @change="nodeState.thresh = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-ratio', label: 'Ratio', help: 'comp_ratio', value: num(nodeState.ratio),
          min: CompressorUiConstants.MIN_RATIO, max: CompressorUiConstants.MAX_RATIO, step: 0.1,
          text: `${num(nodeState.ratio).toFixed(1)} : 1`
        }" @change="nodeState.ratio = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-knee', label: 'Soft Knee Width', help: 'comp_knee', value: num(nodeState.knee),
          min: CompressorUiConstants.MIN_KNEE_DB, max: CompressorUiConstants.MAX_KNEE_DB, step: 0.5,
          text: `${num(nodeState.knee).toFixed(1)} dB`
        }" @change="nodeState.knee = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-mk', label: 'Makeup Gain', help: 'comp_makeup', value: num(nodeState.makeup),
          min: CompressorUiConstants.MIN_MAKEUP_DB, max: CompressorUiConstants.MAX_MAKEUP_DB, step: 0.5,
          text: `${signedText(num(nodeState.makeup))} dB`
        }" @change="nodeState.makeup = $event" />
      </template>
      <template #timing>
        <ParamSlider :slider="{
          id: 'val-comp-att', label: 'Attack Time', help: 'comp_attack', value: num(nodeState.attack),
          min: CompressorUiConstants.MIN_ATTACK_MS, max: CompressorUiConstants.MAX_ATTACK_MS, step: 0.5,
          text: `${num(nodeState.attack).toFixed(1)} ms`
        }" @change="nodeState.attack = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-rel', label: 'Release Time', help: 'comp_release', value: num(nodeState.release),
          min: CompressorUiConstants.MIN_RELEASE_MS, max: CompressorUiConstants.MAX_RELEASE_MS, step: 5,
          text: `${nodeState.release} ms`
        }" @change="nodeState.release = $event" />
        <ParamSlider :slider="{
          id: 'val-comp-la', label: 'Lookahead Buffer', help: 'comp_lookahead',
          value: num(nodeState.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS),
          min: CompressorUiConstants.MIN_LOOKAHEAD_MS, max: CompressorUiConstants.MAX_LOOKAHEAD_MS, step: 0.5,
          text: `${num(nodeState.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS).toFixed(1)} ms`
        }" @change="nodeState.lookahead = $event" />
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Release (PDR)</span><HelpBtn help-key="comp_auto_release" /></span>
            <span class="ra-param-val ra-param-val--below">{{ nodeState.autoRelease !== false ? 'On (Program-Dependent)' : 'Off (Manual)' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Adaptive Release (PDR)">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.autoRelease !== false }" :aria-pressed="nodeState.autoRelease !== false" @click="applyPopupToggle('autoRelease', true)">On (Adaptive)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.autoRelease === false }" :aria-pressed="nodeState.autoRelease === false" @click="applyPopupToggle('autoRelease', false)">Off (Fixed)</button>
          </div>
        </div>
      </template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Level Detector Mode</span><HelpBtn help-key="comp_detect_mode" /></span>
            <span class="ra-param-val">{{ detMode }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Level Detector Mode">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': detMode === CompressorUiConstants.DETECT_MODE_RMS }" :aria-pressed="detMode === CompressorUiConstants.DETECT_MODE_RMS" @click="applyPopupToggle('detectMode', CompressorUiConstants.DETECT_MODE_RMS)">RMS Envelope (Vocal Smooth)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': detMode === CompressorUiConstants.DETECT_MODE_PEAK }" :aria-pressed="detMode === CompressorUiConstants.DETECT_MODE_PEAK" @click="applyPopupToggle('detectMode', CompressorUiConstants.DETECT_MODE_PEAK)">Peak Detector (Transient Fast)</button>
          </div>
        </div>
        <ParamSlider :slider="{
          id: 'val-comp-rms-win', label: 'RMS Integration Window', help: 'comp_rms_window',
          value: num(nodeState.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS),
          min: CompressorUiConstants.MIN_RMS_WINDOW_MS, max: CompressorUiConstants.MAX_RMS_WINDOW_MS, step: 0.5,
          text: `${num(nodeState.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS).toFixed(1)} ms`
        }" @change="nodeState.rmsWindowMs = $event" />
        <ParamSlider class="ra-param-card--wide" :slider="{
          id: 'val-comp-sc-hpf', label: 'Sidechain High-Pass', help: 'comp_sc_hpf',
          value: num(nodeState.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ),
          min: CompressorUiConstants.MIN_SIDECHAIN_HPF_HZ, max: CompressorUiConstants.MAX_SIDECHAIN_HPF_HZ, step: 5,
          text: `${Math.round(num(nodeState.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ))} Hz`
        }" @change="nodeState.sidechainHpfHz = $event" />
      </template>
    </SubTabs>
  </div>
</template>
