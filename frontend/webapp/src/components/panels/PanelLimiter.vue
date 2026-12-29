<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { LimiterPresetUiCatalog, LimiterUiConstants, SILENCE_TEXT } from '../../constants/dspUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { applyPopupToggle, handleLimiterCeiling, setLimiterReaction } from '../../workstation/wsPopup';
import { bridge } from '../../workstation/wsState';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';
import SubTabs from './SubTabs.vue';
import LimiterLiveCard from './LimiterLiveCard.vue';
import { nodeCustomMetrics } from '../../workstation/liveTelemetry';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The value of the input or list an event came from. */
const val = (ev: Event): string => (ev.target as HTMLInputElement).value;

const ceil = computed(() => (props.nodeState.ceiling !== undefined ? Number(props.nodeState.ceiling) : LimiterUiConstants.DEFAULT_CEILING_DB));
const rMode = computed(() => {
  if (props.nodeState.reactionMode) return String(props.nodeState.reactionMode);
  return Number(props.nodeState.release) <= LimiterUiConstants.FAST_RELEASE_MS + LimiterUiConstants.REACTION_GUESS_MARGIN_MS ? LimiterUiConstants.REACTION_FAST : LimiterUiConstants.REACTION_SMOOTH;
});
const release = computed(() => num(props.nodeState.release, LimiterUiConstants.DEFAULT_RELEASE_MS));
const lookahead = computed(() => num(props.nodeState.lookahead, LimiterUiConstants.DEFAULT_LOOKAHEAD_MS));
const holdMs = computed(() => num(props.nodeState.holdMs, LimiterUiConstants.DEFAULT_HOLD_MS));
const truePeak = computed(() => props.nodeState.truePeak !== false);
const autoRel = computed(() => props.nodeState.autoRelease !== false);
const reactionLabel = computed(() =>
  rMode.value === LimiterUiConstants.REACTION_FAST ? `Instant (${LimiterUiConstants.FAST_RELEASE_MS.toFixed(0)} ms)` : `Smooth (${LimiterUiConstants.SMOOTH_RELEASE_MS.toFixed(0)} ms)`
);

// Animation of the Basic mode Scream Guard.
const barWidth = ref('');
const levelText = ref('');
const limiting = ref(false);
const grText = ref('0.0');
let animId: number | null = null;
let animTime = 0;

/** One frame of the level display: live values, or an example while there are none. */
function frame(): void {
  animTime += 0.055;
  const ceilingDb = ceil.value;
  const ceilPct = LimiterUiConstants.dbToMeterPct(ceilingDb);
  let peakDb = LimiterUiConstants.METER_MIN_DB;
  let grDb = 0.0;
  let isLimiting = false;
  const telem = bridge.online ? bridge.latestTelemetry : null;
  if (telem) {
    const limiterReading = nodeCustomMetrics(telem, 'limiter');
    const outTp = limiterReading ? limiterReading[LimiterUiConstants.TELEM_OUTPUT_TRUE_PEAK_DBTP] : null;
    if (typeof outTp === 'number') peakDb = outTp;
    else if (typeof telem.output_peak_dbfs === 'number') peakDb = telem.output_peak_dbfs;
    isLimiting = Boolean(limiterReading && limiterReading[LimiterUiConstants.TELEM_IS_LIMITING]) || peakDb >= ceilingDb - LimiterUiConstants.LIMITING_MARGIN_DB;
    const reduction = limiterReading ? limiterReading[LimiterUiConstants.TELEM_GAIN_REDUCTION_DB] : null;
    grDb = typeof reduction === 'number' ? Math.abs(reduction) : Math.max(0, peakDb - ceilingDb);
  } else {
    const spike = Math.pow(Math.max(0, Math.sin(animTime * 2.2)), 4);
    const base = 0.45 + 0.25 * Math.sin(animTime * 1.1);
    const speechPeak = Math.min(1.0, base + spike * 0.45);
    peakDb = 20.0 * Math.log10(Math.max(0.0001, speechPeak));
    isLimiting = speechPeak >= Math.pow(10, ceilingDb / 20.0);
    grDb = Math.max(0, peakDb - ceilingDb);
  }
  barWidth.value = `${Math.min(ceilPct, LimiterUiConstants.dbToMeterPct(peakDb)).toFixed(1)}%`;
  levelText.value = peakDb <= LimiterUiConstants.METER_MIN_DB ? SILENCE_TEXT : `${peakDb.toFixed(1)} dB`;
  limiting.value = isLimiting;
  grText.value = grDb.toFixed(1);
  animId = requestAnimationFrame(frame);
}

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
        <div class="ra-scream-guard-card">
          <div class="ra-normalizer-header">
            <span class="ra-normalizer-title">
              <span>Brickwall Peak &amp; Scream Guard</span>
              <HelpBtn help-key="lim_ceiling" />
            </span>
            <span id="scream-blocked-badge" class="ra-scream-blocked-badge" :class="{ 'is-active': limiting }">
              <span id="scream-blocked-icon">{{ limiting ? '🛡️' : '●' }}</span> <span id="scream-blocked-text">{{ limiting ? `Scream Blocked (-${grText} dB)` : 'Ceiling Protected' }}</span>
            </span>
          </div>
          <div class="ra-level-row">
            <span>Your level</span>
            <div class="ra-scream-meter-lane">
              <div id="scream-live-bar" class="ra-scream-live-bar" :style="barWidth ? { width: barWidth } : undefined"></div>
              <div id="scream-ceiling-marker" class="ra-scream-ceiling-marker" :style="{ left: `${LimiterUiConstants.dbToMeterPct(ceil).toFixed(1)}%` }">
                <div class="ra-scream-ceiling-tag">{{ ceil.toFixed(1) }} dBFS</div>
              </div>
            </div>
            <span class="ra-level-row__value">{{ levelText }}</span>
          </div>
          <div class="ra-normalizer-telemetry-row">
            <div class="ra-telem-pill ra-pill-target"><span>Scream Ceiling:</span><strong id="telem-lim-ceil">{{ ceil.toFixed(1) }} dBFS</strong></div>
            <div class="ra-telem-pill ra-pill-whisper"><span>Lookahead:</span><strong id="telem-lim-la">{{ lookahead.toFixed(1) }} ms (Zero Clip)</strong></div>
            <div class="ra-telem-pill ra-pill-scream"><span>Ear Protection:</span><strong>100% Guaranteed</strong></div>
          </div>
        </div>
        <LimiterLiveCard />
      </template>
      <template #main>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Maximum Scream Ceiling</span><HelpBtn help-key="lim_ceiling" /></span>
            <span id="val-lim-ceil" class="ra-param-val">{{ ceil.toFixed(1) }} dBFS</span>
          </div>
          <input id="slider-lim-ceil" type="range" class="ra-param-slider" :min="LimiterUiConstants.MIN_CEILING_DB" :max="LimiterUiConstants.MAX_CEILING_DB" step="0.1" :value="ceil" @input="handleLimiterCeiling(val($event))">
          <div class="ra-target-vol-pills ra-target-vol-pills--grid">
            <button v-for="chip in LimiterPresetUiCatalog.CEILING_CHIPS" :key="chip.db" type="button" class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-lim-chip-btn ra-two-line"
              :class="{ 'is-active': ceil === chip.db }" :data-val="chip.db" @click="handleLimiterCeiling(chip.db)"><ChipLabel :text="chip.label" /></button>
          </div>
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Yell Clamp Reaction &amp; Recovery</span><HelpBtn help-key="lim_reaction" /></span>
            <span id="val-lim-reaction" class="ra-param-val ra-param-val--below">{{ reactionLabel }}</span>
          </div>
          <div class="ra-lim-reaction-group">
            <button type="button" class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-two-line" :class="{ 'is-active': rMode === LimiterUiConstants.REACTION_FAST }" :data-mode="LimiterUiConstants.REACTION_FAST" @click="setLimiterReaction(LimiterUiConstants.REACTION_FAST)"><ChipLabel text="Fast (Gaming / Screams)" /></button>
            <button type="button" class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-two-line" :class="{ 'is-active': rMode === LimiterUiConstants.REACTION_SMOOTH }" :data-mode="LimiterUiConstants.REACTION_SMOOTH" @click="setLimiterReaction(LimiterUiConstants.REACTION_SMOOTH)"><ChipLabel text="Smooth (Radio / Podcast)" /></button>
          </div>
          <div class="ra-form-hint ra-param-note">
            {{ rMode === LimiterUiConstants.REACTION_FAST ? 'Instantly resets after a loud yell so following quiet words are not swallowed.' : 'Gently fades out after sustained loud speech for seamless radio tone.' }}
          </div>
        </div>
      </template>
    </SubTabs>
  </div>

  <div v-else class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live><LimiterLiveCard /></template>
      <template #levels>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Ceiling</span><HelpBtn help-key="lim_ceiling" /></span>
            <span id="val-lim-ceil" class="ra-param-val">{{ ceil.toFixed(1) }} dBFS</span>
          </div>
          <input type="range" class="ra-param-slider" :min="LimiterUiConstants.MIN_CEILING_DB" :max="LimiterUiConstants.MAX_CEILING_DB" step="0.1" :value="ceil" @input="nodeState.ceiling = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>True-Peak 4× ISP Guard</span><HelpBtn help-key="lim_true_peak" /></span>
            <span class="ra-param-val">{{ truePeak ? 'Enabled' : 'Sample Only' }}</span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': truePeak }" @click="applyPopupToggle('truePeak', true)">True-Peak On</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !truePeak }" @click="applyPopupToggle('truePeak', false)">Off</button>
          </div>
        </div>
      </template>
      <template #timing>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Release Time</span><HelpBtn help-key="lim_release" /></span>
            <span id="val-lim-rel" class="ra-param-val">{{ release.toFixed(0) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="LimiterUiConstants.MIN_RELEASE_MS" :max="LimiterUiConstants.MAX_RELEASE_MS" step="5" :value="release" @input="nodeState.release = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Lookahead Buffer</span><HelpBtn help-key="lim_lookahead" /></span>
            <span id="val-lim-la" class="ra-param-val">{{ lookahead.toFixed(1) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="LimiterUiConstants.MIN_LOOKAHEAD_MS" :max="LimiterUiConstants.MAX_LOOKAHEAD_MS" step="0.1" :value="lookahead" @input="nodeState.lookahead = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Peak Hold Time</span><HelpBtn help-key="lim_hold" /></span>
            <span id="val-lim-hold" class="ra-param-val">{{ holdMs.toFixed(2) }} ms</span>
          </div>
          <input type="range" class="ra-param-slider" :min="LimiterUiConstants.MIN_HOLD_MS" :max="LimiterUiConstants.MAX_HOLD_MS" step="0.05" :value="holdMs" @input="nodeState.holdMs = parseFloat(val($event))">
        </div>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Release (PDR)</span><HelpBtn help-key="lim_auto_release" /></span>
          </div>
          <div class="ra-seg-options">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': autoRel }" @click="applyPopupToggle('autoRelease', true)">On (Adaptive)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !autoRel }" @click="applyPopupToggle('autoRelease', false)">Off (Fixed)</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
