<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { clampNumber } from '../../../../shared/src/types/common';
import { CompressorUiConstants, SILENCE_TEXT } from '../../constants/dspUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { applyPopupToggle, deriveCompSimpleFromDsp, handleCompMacro } from '../../workstation/wsPopup';
import { bridge } from '../../workstation/wsState';
import CompLiveCard from './CompLiveCard.vue';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';
import { compMetrics, levelPercent, lufsText } from '../../workstation/liveTelemetry';
import { signedText } from '../../workstation/minusSign';

const props = defineProps<{ type: NodeId; s: NodeBaseState; adv: boolean }>();
deriveCompSimpleFromDsp(props.s);

/** The value of the input or list an event came from. */
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;
const TARGET_VOL_CHOICES: readonly { value: number; label: string }[] = [
  { value: -6, label: 'Soft (-6 dB)' },
  { value: 0, label: 'Discord / Stream (0 dB)' },
  { value: 3, label: 'YouTube Loud (+3 dB)' },
  { value: 6, label: 'Max Broadcast (+6 dB)' },
];
const wb = computed(() => num(props.s.whisperBoost, CompressorUiConstants.DEFAULT_WHISPER_BOOST_DB));
const yt = computed(() => num(props.s.yellTame, CompressorUiConstants.DEFAULT_YELL_TAME_PCT));
const tv = computed(() => num(props.s.targetVol, CompressorUiConstants.DEFAULT_TARGET_VOL_DB));
const detMode = computed(() => (props.s.detectMode === CompressorUiConstants.DETECT_MODE_PEAK ? CompressorUiConstants.DETECT_MODE_PEAK : CompressorUiConstants.DETECT_MODE_RMS));

// Animation of the Basic mode level normalizer.
const SILENCE_DB = -60;
const barWidth = ref('');
const levelText = ref('');
const livePill = ref<string | null>(null);
const liveWhisper = ref<string | null>(null);
const liveScream = ref<string | null>(null);
let animId: number | null = null;
let animTime = 0;

/** One frame of the level display: live values, or an example while there are none. */
function frame(): void {
  animTime += 0.05;
  const telem = bridge.online ? bridge.latestTelemetry : null;
  if (telem) {
    const cm = compMetrics(telem);
    const hasCm = cm && Object.keys(cm).length > 0 ? cm : null;
    const outDb = hasCm && typeof hasCm.output_dbfs === 'number'
      ? hasCm.output_dbfs
      : typeof telem.output_rms_dbfs === 'number' ? telem.output_rms_dbfs : -60.0;
    levelText.value = outDb <= SILENCE_DB ? SILENCE_TEXT : `${outDb.toFixed(1)} dB`;
    barWidth.value = `${Math.round(levelPercent(outDb, SILENCE_DB))}%`;
    if (hasCm) {
      const boost = hasCm[CompressorUiConstants.TELEM_WHISPER_BOOST_DB];
      if (typeof boost === 'number') liveWhisper.value = `+${boost.toFixed(1)} dB`;
      if (typeof hasCm.gain_reduction_db === 'number') {
        liveScream.value = `${hasCm.gain_reduction_db.toFixed(1)} dB`;
        livePill.value = hasCm.gain_reduction_db < -0.3 ? '● Compressing' : '● Live Signal';
      }
    }
  } else {
    const cycle = Math.sin(animTime * 1.8);
    const subCycle = Math.sin(animTime * 0.7);
    const raw = clampNumber(0.5 + 0.35 * cycle + 0.15 * subCycle, 0.08, 0.96);
    let out = raw;
    if (raw < 0.35) out += (wb.value / 12) * (0.42 - raw);
    else if (raw > 0.68) out -= (yt.value / 100) * (raw - 0.65);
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
  const cm = compMetrics(bridge.latestTelemetry);
  return cm ? lufsText(cm[CompressorUiConstants.TELEM_MOMENTARY_LUFS]) : CompressorUiConstants.LUFS_NO_READING_TEXT;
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
              <HelpBtn k="comp_whisper_boost" />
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
            <div class="ra-telem-pill ra-pill-whisper"><span>Whisper Lift:</span><strong id="telem-whisper-val">{{ liveWhisper ?? `+${wb.toFixed(1)} dB` }}</strong></div>
            <div class="ra-telem-pill ra-pill-scream"><span>Scream Tamed:</span><strong id="telem-scream-val">{{ liveScream ?? `-${(yt * 0.12).toFixed(1)} dB` }}</strong></div>
            <div class="ra-telem-pill ra-pill-target"><span>Target Vocal Level:</span><strong id="telem-target-val">{{ signedText(tv) }} dB</strong></div>
            <div class="ra-telem-pill ra-pill-lufs"><span>Momentary Loudness:</span><strong id="telem-comp-lufs">{{ lufs }}</strong></div>
          </div>
        </div>
      </template>
      <template #main>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Boost Whispers (Quiet Speech)</span><HelpBtn k="comp_whisper_boost" /></span>
            <span id="val-comp-wb" class="ra-param-val ra-param-val--below">+{{ wb.toFixed(1) }} dB ({{ wb >= 8 ? 'Heavy' : wb >= 4 ? 'Moderate' : 'Gentle' }})</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_WHISPER_BOOST_DB" :max="CompressorUiConstants.MAX_WHISPER_BOOST_DB" step="0.5" :value="wb" @input="onMacro('whisperBoost', val($event))">
          <div class="ra-param-scale">
            <span>Natural (0 dB)</span><span>Gentle (+4 dB)</span><span>Max (+12 dB)</span>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Limit Yells (Ear Saver)</span><HelpBtn k="comp_yell_tame" /></span>
            <span id="val-comp-yt" class="ra-param-val ra-param-val--below">{{ num(s.ratio).toFixed(1) }}:1 ({{ yt >= 75 ? 'Iron Clamp' : yt >= 45 ? 'Heavy' : 'Balanced' }})</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_YELL_TAME_PCT" :max="CompressorUiConstants.MAX_YELL_TAME_PCT" step="5" :value="yt" @input="onMacro('yellTame', val($event))">
          <div class="ra-param-scale">
            <span>Gentle (2:1)</span><span>Balanced (4:1)</span><span>Iron Clamp (8:1)</span>
          </div>
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Target Output Volume (What You Hear)</span><HelpBtn k="comp_target_vol" /></span>
            <span id="val-comp-tv" class="ra-param-val">{{ signedText(tv) }} dB</span>
          </div>
          <input id="slider-comp-tv" type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_TARGET_VOL_DB" :max="CompressorUiConstants.MAX_TARGET_VOL_DB" step="0.5" :value="tv" @input="onMacro('targetVol', val($event))">
          <div class="ra-target-vol-pills">
            <button v-for="p in TARGET_VOL_CHOICES" :key="p.value"
              type="button" class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-two-line" :class="{ 'is-active': tv === p.value }" :data-val="p.value" @click="onMacro('targetVol', p.value)"><ChipLabel :text="p.label" /></button>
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
            <span class="ra-param-name-wrap"><span>Threshold</span><HelpBtn k="comp_thresh" /></span>
            <span id="val-comp-thresh" class="ra-param-val">{{ num(s.thresh).toFixed(1) }} dB</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_THRESH_DB" :max="CompressorUiConstants.MAX_THRESH_DB" step="0.1" :value="s.thresh" @input="s.thresh = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ratio</span><HelpBtn k="comp_ratio" /></span>
            <span id="val-comp-ratio" class="ra-param-val">{{ num(s.ratio).toFixed(1) }} : 1</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_RATIO" :max="CompressorUiConstants.MAX_RATIO" step="0.1" :value="s.ratio" @input="s.ratio = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Soft Knee Width</span><HelpBtn k="comp_knee" /></span>
            <span id="val-comp-knee" class="ra-param-val">{{ num(s.knee).toFixed(1) }} dB</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_KNEE_DB" :max="CompressorUiConstants.MAX_KNEE_DB" step="0.5" :value="s.knee" @input="s.knee = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Makeup Gain</span><HelpBtn k="comp_makeup" /></span>
            <span id="val-comp-mk" class="ra-param-val">{{ signedText(num(s.makeup)) }} dB</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_MAKEUP_DB" :max="CompressorUiConstants.MAX_MAKEUP_DB" step="0.5" :value="s.makeup" @input="s.makeup = parseFloat(val($event))">
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Attack Time</span><HelpBtn k="comp_attack" /></span>
            <span id="val-comp-att" class="ra-param-val">{{ num(s.attack).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_ATTACK_MS" :max="CompressorUiConstants.MAX_ATTACK_MS" step="0.5" :value="s.attack" @input="s.attack = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Release Time</span><HelpBtn k="comp_release" /></span>
            <span id="val-comp-rel" class="ra-param-val">{{ s.release }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_RELEASE_MS" :max="CompressorUiConstants.MAX_RELEASE_MS" step="5" :value="s.release" @input="s.release = parseInt(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead Buffer</span></span>
            <span id="val-comp-la" class="ra-param-val">{{ num(s.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_LOOKAHEAD_MS" :max="CompressorUiConstants.MAX_LOOKAHEAD_MS" step="0.5" :value="num(s.lookahead, CompressorUiConstants.DEFAULT_LOOKAHEAD_MS)" @input="s.lookahead = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Release (PDR)</span><HelpBtn k="comp_auto_release" /></span>
            <span class="ra-param-val ra-param-val--below">{{ s.autoRelease !== false ? 'On (Program-Dependent)' : 'Off (Manual)' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.autoRelease !== false }" @click="applyPopupToggle('autoRelease', true)">On (Adaptive)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': s.autoRelease === false }" @click="applyPopupToggle('autoRelease', false)">Off (Fixed)</button>
          </div>
        </div>
      </template>
      <template #detection>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Level Detector Mode</span><HelpBtn k="comp_detect_mode" /></span>
            <span class="ra-param-val">{{ detMode }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': detMode === CompressorUiConstants.DETECT_MODE_RMS }" @click="applyPopupToggle('detectMode', CompressorUiConstants.DETECT_MODE_RMS)">RMS Envelope (Vocal Smooth)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': detMode === CompressorUiConstants.DETECT_MODE_PEAK }" @click="applyPopupToggle('detectMode', CompressorUiConstants.DETECT_MODE_PEAK)">Peak Detector (Transient Fast)</button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>RMS Integration Window</span><HelpBtn k="comp_rms_window" /></span>
            <span id="val-comp-rms-win" class="ra-param-val">{{ num(s.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS).toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_RMS_WINDOW_MS" :max="CompressorUiConstants.MAX_RMS_WINDOW_MS" step="0.5" :value="num(s.rmsWindowMs, CompressorUiConstants.DEFAULT_RMS_WINDOW_MS)" @input="s.rmsWindowMs = parseFloat(val($event))">
        </div>
        <div class="ra-param-card ra-param-card--wide">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Sidechain High-Pass</span><HelpBtn k="comp_sc_hpf" /></span>
            <span id="val-comp-sc-hpf" class="ra-param-val">{{ Math.round(num(s.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ)) }} Hz</span>
          </div>
          <input type="range" class="ra-param-slider" :min="CompressorUiConstants.MIN_SIDECHAIN_HPF_HZ" :max="CompressorUiConstants.MAX_SIDECHAIN_HPF_HZ" step="5" :value="num(s.sidechainHpfHz, CompressorUiConstants.DEFAULT_SIDECHAIN_HPF_HZ)" @input="s.sidechainHpfHz = parseFloat(val($event))">
        </div>
      </template>
    </SubTabs>
  </div>
</template>
