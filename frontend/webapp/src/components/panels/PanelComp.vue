<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { clampNumber } from '../../../../shared/src/types/common';
import { COMP_TARGET_VOL_CHOICES } from '../../constants/basicChoices';
import { CompressorUiConstants, SILENCE_TEXT } from '../../constants/dspUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { applyPopupToggle, deriveCompSimpleFromDsp, handleCompMacro } from '../../workstation/wsPopup';
import { bridge } from '../../workstation/wsState';
import CompLiveCard from './CompLiveCard.vue';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';
import { compMetrics, levelPercent, lufsText, type Metrics } from '../../workstation/liveTelemetry';
import { signedText } from '../../workstation/minusSign';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
deriveCompSimpleFromDsp(props.nodeState);

/** The value of the input or list an event came from. */
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;
const whisperBoost = computed(() => num(props.nodeState.whisperBoost, CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB));
const yellTame = computed(() => num(props.nodeState.yellTame, CompressorUiConstants.DEFAULT_YELL_TAME_PCT));
const targetVolume = computed(() => num(props.nodeState.targetVol, CompressorUiConstants.DEFAULT_TARGET_VOL_DB));
const detMode = computed(() => (props.nodeState.detectMode === CompressorUiConstants.DETECT_MODE_PEAK ? CompressorUiConstants.DETECT_MODE_PEAK : CompressorUiConstants.DETECT_MODE_RMS));

// Animation of the Basic mode level normalizer.
const barWidth = ref('');
const levelText = ref('');
const livePill = ref<string | null>(null);
const liveWhisper = ref<string | null>(null);
const liveScream = ref<string | null>(null);
let animId: number | null = null;
let animTime = 0;

/** The level the display shows: the compressor's own, else the output's, else silence. */
function outputLevel(reading: Metrics | null, telem: Record<string, unknown>): number {
  const own = reading?.[CompressorUiConstants.TELEM_OUTPUT_DBFS];
  if (typeof own === 'number') return own;
  return typeof telem.output_rms_dbfs === 'number' ? telem.output_rms_dbfs : CompressorUiConstants.METER_FLOOR_DB;
}

/** A whisper boost in one word. */
function whisperWord(boostDb: number): string {
  if (boostDb >= CompressorUiConstants.HEAVY_WHISPER_BOOST_DB) return 'Heavy';
  return boostDb >= CompressorUiConstants.MODERATE_WHISPER_BOOST_DB ? 'Moderate' : 'Gentle';
}

/** A yell clamp in one word. */
function yellWord(amountPct: number): string {
  if (amountPct >= CompressorUiConstants.IRON_CLAMP_YELL_TAME_PCT) return 'Iron Clamp';
  return amountPct >= CompressorUiConstants.HEAVY_YELL_TAME_PCT ? 'Heavy' : 'Balanced';
}

/** One frame of the level display: live values, or an example while there are none. */
function frame(): void {
  animTime += 0.05;
  const telem = bridge.online ? bridge.latestTelemetry : null;
  if (telem) {
    const compReading = compMetrics(telem);
    const fullReading = compReading && Object.keys(compReading).length > 0 ? compReading : null;
    const outDb = outputLevel(fullReading, telem);
    const floorDb = CompressorUiConstants.METER_FLOOR_DB;
    levelText.value = outDb <= floorDb ? SILENCE_TEXT : `${outDb.toFixed(1)} dB`;
    barWidth.value = `${Math.round(levelPercent(outDb, floorDb))}%`;
    if (fullReading) {
      const boost = fullReading[CompressorUiConstants.TELEM_WHISPER_BOOST_DB];
      if (typeof boost === 'number') liveWhisper.value = `+${boost.toFixed(1)} dB`;
      const reduction = fullReading[CompressorUiConstants.TELEM_GAIN_REDUCTION_DB];
      if (typeof reduction === 'number') {
        liveScream.value = `${reduction.toFixed(1)} dB`;
        const isCompressing = reduction < CompressorUiConstants.COMPRESSING_GAIN_REDUCTION_DB;
        livePill.value = isCompressing ? '● Compressing' : '● Live Signal';
      }
    }
  } else {
    const cycle = Math.sin(animTime * 1.8);
    const subCycle = Math.sin(animTime * 0.7);
    const raw = clampNumber(0.5 + 0.35 * cycle + 0.15 * subCycle, 0.08, 0.96);
    let out = raw;
    if (raw < 0.35) out += (whisperBoost.value / 12) * (0.42 - raw);
    else if (raw > 0.68) out -= (yellTame.value / 100) * (raw - 0.65);
    levelText.value = '';
    barWidth.value = `${Math.round(out * 100)}%`;
  }
  animId = requestAnimationFrame(frame);
}

/** Set a Basic choice and forget the reading it makes out of date. */
function onMacro(key: 'whisperBoost' | 'yellTame' | 'targetVol', v: string | number): void {
  handleCompMacro(key, v);
  if (key === 'whisperBoost') liveWhisper.value = null;
  if (key === 'yellTame') liveScream.value = null;
}

const lufs = computed(() => {
  const compReading = compMetrics(bridge.latestTelemetry);
  return compReading ? lufsText(compReading[CompressorUiConstants.TELEM_MOMENTARY_LUFS]) : CompressorUiConstants.LUFS_NO_READING_TEXT;
});

onMounted(() => {
  if (!props.adv) animId = requestAnimationFrame(frame);
});
onBeforeUnmount(() => {
  if (animId) cancelAnimationFrame(animId);
});
</script>

<template>
  <div v-if="!adv" class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live>
        <div class="ra-vocal-normalizer-card">
          <div class="ra-normalizer-header">
            <span class="ra-normalizer-title">
              <span>Dynamic Vocal Normalizer</span>
              <HelpBtn help-key="comp_whisper_boost" />
            </span>
            <span id="norm-status-pill" class="ra-normalizer-status-pill">{{ livePill ?? '● Uniform Output' }}</span>
          </div>
          <div class="ra-normalizer-visual-wrap">
            <div class="ra-normalizer-meter-lane">
              <div class="ra-normalizer-zone ra-zone-whisper">Whispers</div>
              <div class="ra-normalizer-zone ra-zone-target">Target Window</div>
              <div class="ra-normalizer-zone ra-zone-scream">Yells / Screams</div>
              <div class="ra-normalizer-target-marker"></div>
            </div>
            <div class="ra-level-row">
              <span>Your level</span>
              <div class="ra-level-row__track"><div id="norm-live-bar" class="ra-level-row__fill" :style="barWidth ? { width: barWidth } : undefined"></div></div>
              <span class="ra-level-row__value">{{ levelText }}</span>
            </div>
          </div>
          <div class="ra-normalizer-telemetry-row">
            <div class="ra-telem-pill ra-pill-whisper"><span>Whisper Lift:</span><strong id="telem-whisper-val">{{ liveWhisper ?? `+${whisperBoost.toFixed(1)} dB` }}</strong></div>
            <div class="ra-telem-pill ra-pill-scream"><span>Scream Tamed:</span><strong id="telem-scream-val">{{ liveScream ?? `-${(yellTame * 0.12).toFixed(1)} dB` }}</strong></div>
            <div class="ra-telem-pill ra-pill-target"><span>Target Vocal Level:</span><strong id="telem-target-val">{{ signedText(targetVolume) }} dB</strong></div>
            <div class="ra-telem-pill ra-pill-lufs"><span>Momentary Loudness:</span><strong id="telem-comp-lufs">{{ lufs }}</strong></div>
          </div>
        </div>
      </template>
      <template #main>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Boost Whispers (Quiet Speech)</span><HelpBtn help-key="comp_whisper_boost" /></span>
            <span id="val-comp-wb" class="ra-param-val ra-param-val--below">+{{ whisperBoost.toFixed(1) }} dB ({{ whisperWord(whisperBoost) }})</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_WHISPER_BOOST_DB" :max="CompressorUiConstants.MAX_WHISPER_BOOST_DB" step="0.5" :value="whisperBoost" @input="onMacro('whisperBoost', val($event))">
          <div class="ra-param-scale">
            <span>Natural (0 dB)</span><span>Gentle (+4 dB)</span><span>Max (+12 dB)</span>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Limit Yells (Ear Saver)</span><HelpBtn help-key="comp_yell_tame" /></span>
            <span id="val-comp-yt" class="ra-param-val ra-param-val--below">{{ num(nodeState.ratio).toFixed(1) }}:1 ({{ yellWord(yellTame) }})</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_YELL_TAME_PCT" :max="CompressorUiConstants.MAX_YELL_TAME_PCT" step="5" :value="yellTame" @input="onMacro('yellTame', val($event))">
          <div class="ra-param-scale">
            <span>Gentle (2:1)</span><span>Balanced (4:1)</span><span>Iron Clamp (8:1)</span>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Target Output Volume (What You Hear)</span><HelpBtn help-key="comp_target_vol" /></span>
            <span id="val-comp-tv" class="ra-param-val">{{ signedText(targetVolume) }} dB</span>
          </div>
          <input id="slider-comp-tv" type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_TARGET_VOL_DB" :max="CompressorUiConstants.MAX_TARGET_VOL_DB" step="0.5" :value="targetVolume" @input="onMacro('targetVol', val($event))">
          <div class="ra-target-vol-pills">
            <button
              v-for="p in COMP_TARGET_VOL_CHOICES"
              :key="p.value"
              type="button"
              class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-two-line"
              :class="{ 'is-active': targetVolume === p.value }"
              :data-val="p.value"
              @click="onMacro('targetVol', p.value)"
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
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_THRESH_DB" :max="CompressorUiConstants.MAX_THRESH_DB" step="0.1" :value="nodeState.thresh" @input="nodeState.thresh = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ratio</span><HelpBtn help-key="comp_ratio" /></span>
            <span id="val-comp-ratio" class="ra-param-val">{{ num(nodeState.ratio).toFixed(1) }} : 1</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_RATIO" :max="CompressorUiConstants.MAX_RATIO" step="0.1" :value="nodeState.ratio" @input="nodeState.ratio = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Soft Knee Width</span><HelpBtn help-key="comp_knee" /></span>
            <span id="val-comp-knee" class="ra-param-val">{{ num(nodeState.knee).toFixed(1) }} dB</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_KNEE_DB" :max="CompressorUiConstants.MAX_KNEE_DB" step="0.5" :value="nodeState.knee" @input="nodeState.knee = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Makeup Gain</span><HelpBtn help-key="comp_makeup" /></span>
            <span id="val-comp-mk" class="ra-param-val">{{ signedText(num(nodeState.makeup)) }} dB</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_MAKEUP_DB" :max="CompressorUiConstants.MAX_MAKEUP_DB" step="0.5" :value="nodeState.makeup" @input="nodeState.makeup = parseFloat(val($event))">
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Attack Time</span><HelpBtn help-key="comp_attack" /></span>
            <span id="val-comp-att" class="ra-param-val">{{ num(nodeState.attack).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_ATTACK_MS" :max="CompressorUiConstants.MAX_ATTACK_MS" step="0.5" :value="nodeState.attack" @input="nodeState.attack = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Release Time</span><HelpBtn help-key="comp_release" /></span>
            <span id="val-comp-rel" class="ra-param-val">{{ nodeState.release }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_RELEASE_MS" :max="CompressorUiConstants.MAX_RELEASE_MS" step="5" :value="nodeState.release" @input="nodeState.release = parseInt(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead Buffer</span><HelpBtn help-key="comp_lookahead" /></span>
            <span id="val-comp-la" class="ra-param-val">{{ num(nodeState.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_LOOKAHEAD_MS" :max="CompressorUiConstants.MAX_LOOKAHEAD_MS" step="0.5" :value="num(nodeState.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS)" @input="nodeState.lookahead = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Release (PDR)</span><HelpBtn help-key="comp_auto_release" /></span>
            <span class="ra-param-val ra-param-val--below">{{ nodeState.autoRelease !== false ? 'On (Program-Dependent)' : 'Off (Manual)' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.autoRelease !== false }" @click="applyPopupToggle('autoRelease', true)">On (Adaptive)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': nodeState.autoRelease === false }" @click="applyPopupToggle('autoRelease', false)">Off (Fixed)</button>
          </div>
        </div>
      </template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Level Detector Mode</span><HelpBtn help-key="comp_detect_mode" /></span>
            <span class="ra-param-val">{{ detMode }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': detMode === CompressorUiConstants.DETECT_MODE_RMS }" @click="applyPopupToggle('detectMode', CompressorUiConstants.DETECT_MODE_RMS)">RMS Envelope (Vocal Smooth)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': detMode === CompressorUiConstants.DETECT_MODE_PEAK }" @click="applyPopupToggle('detectMode', CompressorUiConstants.DETECT_MODE_PEAK)">Peak Detector (Transient Fast)</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>RMS Integration Window</span><HelpBtn help-key="comp_rms_window" /></span>
            <span id="val-comp-rms-win" class="ra-param-val">{{ num(nodeState.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_RMS_WINDOW_MS" :max="CompressorUiConstants.MAX_RMS_WINDOW_MS" step="0.5" :value="num(nodeState.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS)" @input="nodeState.rmsWindowMs = parseFloat(val($event))">
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Sidechain High-Pass</span><HelpBtn help-key="comp_sc_hpf" /></span>
            <span id="val-comp-sc-hpf" class="ra-param-val">{{ Math.round(num(nodeState.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ)) }} Hz</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_SIDECHAIN_HPF_HZ" :max="CompressorUiConstants.MAX_SIDECHAIN_HPF_HZ" step="5" :value="num(nodeState.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ)" @input="nodeState.sidechainHpfHz = parseFloat(val($event))">
        </div>
      </template>
    </SubTabs>
  </div>
</template>
