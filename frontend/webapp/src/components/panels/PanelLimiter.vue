<script setup lang="ts">
import { computed } from 'vue';
import { LimiterPresetUiCatalog } from '../../constants/limiterPresetUiCatalog';
import { LimiterUiConstants } from '../../constants/limiterUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { num } from '../../workstation/apiValues';
import { handleLimiterCeiling, setLimiterReaction } from '../../workstation/limiterDialog';
import { applyPopupToggle } from '../../workstation/wsPopup';
import ChipLabel from './ChipLabel.vue';
import HelpBtn from './HelpBtn.vue';
import ParamSlider from './ParamSlider.vue';
import SubTabs from './SubTabs.vue';
import LimiterGuardCard from './LimiterGuardCard.vue';
import LimiterLiveCard from './LimiterLiveCard.vue';
import { reactionText } from '../../workstation/limiterReaction';

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();

const ceil = computed(() => (props.nodeState.ceiling !== undefined ? Number(props.nodeState.ceiling) : LimiterUiConstants.DEFAULT_CEILING_DB));
const reactionMode = computed(() => {
  if (props.nodeState.reactionMode) return String(props.nodeState.reactionMode);
  return Number(props.nodeState.release) <= LimiterUiConstants.FAST_RELEASE_MS + LimiterUiConstants.REACTION_GUESS_MARGIN_MS ? LimiterUiConstants.REACTION_FAST : LimiterUiConstants.REACTION_SMOOTH;
});
const release = computed(() => num(props.nodeState.release, LimiterUiConstants.DEFAULT_RELEASE_MS));
const lookahead = computed(() => num(props.nodeState.lookahead, LimiterUiConstants.DEFAULT_LOOKAHEAD_MS));
const holdMs = computed(() => num(props.nodeState.holdMs, LimiterUiConstants.DEFAULT_HOLD_MS));
const truePeak = computed(() => props.nodeState.truePeak !== false);
const autoRel = computed(() => props.nodeState.autoRelease !== false);
const reactionLabel = computed(() => reactionText(reactionMode.value, release.value));
</script>

<template>
  <div v-if="!adv" class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live>
        <LimiterGuardCard :ceiling="ceil" :lookahead="lookahead" :is-bypassed="Boolean(nodeState.bypassed)" />
      </template>
      <template #main>
        <ParamSlider :slider="{
          id: 'val-lim-ceil', inputId: 'slider-lim-ceil', label: 'Maximum Scream Ceiling', help: 'lim_ceiling',
          value: ceil, min: LimiterUiConstants.MIN_CEILING_DB, max: LimiterUiConstants.MAX_CEILING_DB, step: 0.1,
          text: `${ceil.toFixed(1)} dBFS`
        }" @change="handleLimiterCeiling($event)">
          <div class="ra-target-vol-pills ra-target-vol-pills--grid" role="group" aria-label="Maximum Scream Ceiling">
            <button v-for="chip in LimiterPresetUiCatalog.CEILING_CHIPS" :key="chip.db" type="button" class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-lim-chip-btn ra-two-line"
              :class="{ 'is-active': ceil === chip.db }" :aria-pressed="ceil === chip.db" :data-val="chip.db" @click="handleLimiterCeiling(chip.db)"><ChipLabel :text="chip.label" /></button>
          </div>
        </ParamSlider>
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Yell Clamp Reaction &amp; Recovery</span><HelpBtn help-key="lim_reaction" /></span>
            <span id="val-lim-reaction" class="ra-param-val ra-param-val--below">{{ reactionLabel }}</span>
          </div>
          <div class="ra-lim-reaction-group" role="group" aria-label="Yell Clamp Reaction &amp; Recovery">
            <button type="button" class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-two-line" :class="{ 'is-active': reactionMode === LimiterUiConstants.REACTION_FAST }" :aria-pressed="reactionMode === LimiterUiConstants.REACTION_FAST" :data-mode="LimiterUiConstants.REACTION_FAST" @click="setLimiterReaction(LimiterUiConstants.REACTION_FAST)"><ChipLabel text="Fast (Gaming / Screams)" /></button>
            <button type="button" class="ra-seg-opt-btn ra-seg-opt-btn--tinted ra-two-line" :class="{ 'is-active': reactionMode === LimiterUiConstants.REACTION_SMOOTH }" :aria-pressed="reactionMode === LimiterUiConstants.REACTION_SMOOTH" :data-mode="LimiterUiConstants.REACTION_SMOOTH" @click="setLimiterReaction(LimiterUiConstants.REACTION_SMOOTH)"><ChipLabel text="Smooth (Radio / Podcast)" /></button>
          </div>
          <div class="ra-form-hint ra-param-note">
            {{ reactionMode === LimiterUiConstants.REACTION_FAST ? 'Instantly resets after a loud yell so following quiet words are not swallowed.' : 'Gently fades out after sustained loud speech for seamless radio tone.' }}
          </div>
        </div>
      </template>
    </SubTabs>
  </div>

  <div v-else class="ra-param-grid">
    <SubTabs :type="type" :adv="adv">
      <template #live><LimiterLiveCard /></template>
      <template #levels>
        <ParamSlider :slider="{
          id: 'val-lim-ceil', label: 'Ceiling', help: 'lim_ceiling', value: ceil,
          min: LimiterUiConstants.MIN_CEILING_DB, max: LimiterUiConstants.MAX_CEILING_DB, step: 0.1,
          text: `${ceil.toFixed(1)} dBFS`
        }" @change="nodeState.ceiling = $event" />
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>True-Peak 4× ISP Guard</span><HelpBtn help-key="lim_true_peak" /></span>
            <span class="ra-param-val">{{ truePeak ? 'Enabled' : 'Sample Only' }}</span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="True-Peak 4× ISP Guard">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': truePeak }" :aria-pressed="truePeak" @click="applyPopupToggle('truePeak', true)">True-Peak On</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !truePeak }" :aria-pressed="!truePeak" @click="applyPopupToggle('truePeak', false)">Off</button>
          </div>
        </div>
      </template>
      <template #timing>
        <ParamSlider :slider="{
          id: 'val-lim-rel', label: 'Release Time', help: 'lim_release', value: release,
          min: LimiterUiConstants.MIN_RELEASE_MS, max: LimiterUiConstants.MAX_RELEASE_MS, step: 5,
          text: `${release.toFixed(0)} ms`
        }" @change="nodeState.release = $event" />
        <ParamSlider :slider="{
          id: 'val-lim-la', label: 'Lookahead Buffer', help: 'lim_lookahead', value: lookahead,
          min: LimiterUiConstants.MIN_LOOKAHEAD_MS, max: LimiterUiConstants.MAX_LOOKAHEAD_MS, step: 0.1,
          text: `${lookahead.toFixed(1)} ms`
        }" @change="nodeState.lookahead = $event" />
        <ParamSlider :slider="{
          id: 'val-lim-hold', label: 'Peak Hold Time', help: 'lim_hold', value: holdMs,
          min: LimiterUiConstants.MIN_HOLD_MS, max: LimiterUiConstants.MAX_HOLD_MS, step: 0.05,
          text: `${holdMs.toFixed(2)} ms`
        }" @change="nodeState.holdMs = $event" />
        <div class="ra-param-card">
          <div class="ra-param-label-row">
            <span class="ra-param-name-wrap"><span>Adaptive Release (PDR)</span><HelpBtn help-key="lim_auto_release" /></span>
          </div>
          <div class="ra-seg-options" role="group" aria-label="Adaptive Release (PDR)">
            <button class="ra-seg-opt-btn" :class="{ 'is-active': autoRel }" :aria-pressed="autoRel" @click="applyPopupToggle('autoRelease', true)">On (Adaptive)</button>
            <button class="ra-seg-opt-btn" :class="{ 'is-active': !autoRel }" :aria-pressed="!autoRel" @click="applyPopupToggle('autoRelease', false)">Off (Fixed)</button>
          </div>
        </div>
      </template>
    </SubTabs>
  </div>
</template>
