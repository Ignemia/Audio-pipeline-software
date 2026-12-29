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
import SubTabs from './SubTabs.vue';
import { signedText } from '../../workstation/minusSign';
import { inputValue } from '../../workstation/inputEvents';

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
        <CompNormalizerCard :whisper-boost="whisperBoost" :yell-tame="yellTame" :target-volume="targetVolume" />
      </template>
      <template #main>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Boost Whispers (Quiet Speech)</span><HelpBtn help-key="comp_whisper_boost" /></span>
            <span id="val-comp-wb" class="ra-param-val ra-param-val--below">+{{ whisperBoost.toFixed(1) }} dB ({{ whisperWord(whisperBoost) }})</span>
          </div>
          <input type="range" aria-label="Boost Whispers (Quiet Speech)" class="ra-param-slider" :min="CompressorUiConstants.MIN_WHISPER_BOOST_DB" :max="CompressorUiConstants.MAX_WHISPER_BOOST_DB" step="0.5" :value="whisperBoost" @input="handleCompMacro('whisperBoost', inputValue($event))">
          <SliderScale :marks="WHISPER_MARKS" />
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Limit Yells (Ear Saver)</span><HelpBtn help-key="comp_yell_tame" /></span>
            <span id="val-comp-yt" class="ra-param-val ra-param-val--below">{{ runningRatio.toFixed(1) }}:1 ({{ yellWord(yellTame) }})</span>
          </div>
          <input type="range" aria-label="Limit Yells (Ear Saver)" class="ra-param-slider" :min="CompressorUiConstants.MIN_YELL_TAME_PCT" :max="CompressorUiConstants.MAX_YELL_TAME_PCT" step="5" :value="yellTame" :aria-valuetext="`${runningRatio.toFixed(1)} to 1`" @input="handleCompMacro('yellTame', inputValue($event))">
          <SliderScale :marks="YELL_MARKS" />
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Target Output Volume (What Others Hear)</span><HelpBtn help-key="comp_target_vol" /></span>
            <span id="val-comp-tv" class="ra-param-val">{{ signedText(targetVolume) }} dB</span>
          </div>
          <input id="slider-comp-tv" type="range" aria-label="Target Output Volume (What Others Hear)" class="ra-param-slider" :min="CompressorUiConstants.MIN_TARGET_VOL_DB" :max="CompressorUiConstants.MAX_TARGET_VOL_DB" step="0.5" :value="targetVolume" @input="handleCompMacro('targetVol', inputValue($event))">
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
        </div>
      </template>
    </SubTabs>
  </div>

  <div v-else class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live><CompLiveCard /></template>
      <template #levels>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Threshold</span><HelpBtn help-key="comp_thresh" /></span>
            <span id="val-comp-thresh" class="ra-param-val">{{ num(nodeState.thresh).toFixed(1) }} dB</span>
          </div>
          <input type="range" aria-label="Threshold" class="ra-param-slider" :min="CompressorUiConstants.MIN_THRESH_DB" :max="CompressorUiConstants.MAX_THRESH_DB" step="0.1" :value="nodeState.thresh" @input="nodeState.thresh = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ratio</span><HelpBtn help-key="comp_ratio" /></span>
            <span id="val-comp-ratio" class="ra-param-val">{{ num(nodeState.ratio).toFixed(1) }} : 1</span>
          </div>
          <input type="range" aria-label="Ratio" class="ra-param-slider" :min="CompressorUiConstants.MIN_RATIO" :max="CompressorUiConstants.MAX_RATIO" step="0.1" :value="nodeState.ratio" @input="nodeState.ratio = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Soft Knee Width</span><HelpBtn help-key="comp_knee" /></span>
            <span id="val-comp-knee" class="ra-param-val">{{ num(nodeState.knee).toFixed(1) }} dB</span>
          </div>
          <input type="range" aria-label="Soft Knee Width" class="ra-param-slider" :min="CompressorUiConstants.MIN_KNEE_DB" :max="CompressorUiConstants.MAX_KNEE_DB" step="0.5" :value="nodeState.knee" @input="nodeState.knee = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Makeup Gain</span><HelpBtn help-key="comp_makeup" /></span>
            <span id="val-comp-mk" class="ra-param-val">{{ signedText(num(nodeState.makeup)) }} dB</span>
          </div>
          <input type="range" aria-label="Makeup Gain" class="ra-param-slider" :min="CompressorUiConstants.MIN_MAKEUP_DB" :max="CompressorUiConstants.MAX_MAKEUP_DB" step="0.5" :value="nodeState.makeup" @input="nodeState.makeup = parseFloat(inputValue($event))">
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Attack Time</span><HelpBtn help-key="comp_attack" /></span>
            <span id="val-comp-att" class="ra-param-val">{{ num(nodeState.attack).toFixed(1) }} ms</span>
          </div>
          <input type="range" aria-label="Attack Time" class="ra-param-slider" :min="CompressorUiConstants.MIN_ATTACK_MS" :max="CompressorUiConstants.MAX_ATTACK_MS" step="0.5" :value="nodeState.attack" @input="nodeState.attack = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Release Time</span><HelpBtn help-key="comp_release" /></span>
            <span id="val-comp-rel" class="ra-param-val">{{ nodeState.release }} ms</span>
          </div>
          <input type="range" aria-label="Release Time" class="ra-param-slider" :min="CompressorUiConstants.MIN_RELEASE_MS" :max="CompressorUiConstants.MAX_RELEASE_MS" step="5" :value="nodeState.release" @input="nodeState.release = parseInt(inputValue($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead Buffer</span><HelpBtn help-key="comp_lookahead" /></span>
            <span id="val-comp-la" class="ra-param-val">{{ num(nodeState.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS).toFixed(1) }} ms</span>
          </div>
          <input type="range" aria-label="Lookahead Buffer" class="ra-param-slider" :min="CompressorUiConstants.MIN_LOOKAHEAD_MS" :max="CompressorUiConstants.MAX_LOOKAHEAD_MS" step="0.5" :value="num(nodeState.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS)" @input="nodeState.lookahead = parseFloat(inputValue($event))">
        </div>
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
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>RMS Integration Window</span><HelpBtn help-key="comp_rms_window" /></span>
            <span id="val-comp-rms-win" class="ra-param-val">{{ num(nodeState.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS).toFixed(1) }} ms</span>
          </div>
          <input type="range" aria-label="RMS Integration Window" class="ra-param-slider" :min="CompressorUiConstants.MIN_RMS_WINDOW_MS" :max="CompressorUiConstants.MAX_RMS_WINDOW_MS" step="0.5" :value="num(nodeState.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS)" @input="nodeState.rmsWindowMs = parseFloat(inputValue($event))">
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Sidechain High-Pass</span><HelpBtn help-key="comp_sc_hpf" /></span>
            <span id="val-comp-sc-hpf" class="ra-param-val">{{ Math.round(num(nodeState.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ)) }} Hz</span>
          </div>
          <input type="range" aria-label="Sidechain High-Pass" class="ra-param-slider" :min="CompressorUiConstants.MIN_SIDECHAIN_HPF_HZ" :max="CompressorUiConstants.MAX_SIDECHAIN_HPF_HZ" step="5" :value="num(nodeState.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ)" @input="nodeState.sidechainHpfHz = parseFloat(inputValue($event))">
        </div>
      </template>
    </SubTabs>
  </div>
</template>
