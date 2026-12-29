<script setup lang="ts">
import { computed } from 'vue';
import { LimiterPresetUiCatalog } from '../../constants/limiterPresetUiCatalog';
import { LimiterUiConstants } from '../../constants/limiterUiConstants';
import type { NodeBaseState, NodeId } from '../../types/pipeline';
import { handleLimiterCeiling, setLimiterReaction } from '../../workstation/limiterDialog';
import { settingsOf } from '../../workstation/nodeSettings';
import { applyPopupToggle } from '../../workstation/wsPopup';
import RaChoiceRow from '../RaChoiceRow.vue';
import RaHelpBtn from './RaHelpBtn.vue';
import RaParamChoice from './RaParamChoice.vue';
import RaParamSlider from './RaParamSlider.vue';
import type { SliderSpec } from './sliderSpec';
import RaSubTabs from './RaSubTabs.vue';
import RaLimiterGuardCard from './RaLimiterGuardCard.vue';
import RaLimiterLiveCard from './RaLimiterLiveCard.vue';
import { reactionText } from '../../workstation/limiterReaction';

const REACTION_CHOICES = [
  { value: LimiterUiConstants.REACTION_FAST, label: 'Fast (Gaming / Screams)' },
  { value: LimiterUiConstants.REACTION_SMOOTH, label: 'Smooth (Radio / Podcast)' },
];

const props = defineProps<{ type: NodeId; nodeState: NodeBaseState; adv: boolean }>();
/** The settings to show; changes are written to the node's state. */
const settings = computed(() => settingsOf('limiter', props.nodeState));

const ceil = computed(() => settings.value.ceiling);
/** The reaction in use; a state without one is judged by its release time. */
const reactionMode = computed(() => {
  if (props.nodeState.reactionMode) return settings.value.reactionMode;
  return settings.value.release <= LimiterUiConstants.FAST_RELEASE_MS + LimiterUiConstants.REACTION_GUESS_MARGIN_MS ? LimiterUiConstants.REACTION_FAST : LimiterUiConstants.REACTION_SMOOTH;
});
const ceilingSlider = computed((): SliderSpec => ({
  id: 'ra-val-lim-ceil', inputId: 'ra-slider-lim-ceil', label: 'Maximum Scream Ceiling', help: 'lim_ceiling', value: ceil.value,
  min: LimiterUiConstants.MIN_CEILING_DB, max: LimiterUiConstants.MAX_CEILING_DB, step: 0.1, text: `${ceil.value.toFixed(1)} dBFS`,
}));
const release = computed(() => settings.value.release);
const lookahead = computed(() => settings.value.lookahead);
const holdMs = computed(() => settings.value.holdMs);
const truePeak = computed(() => settings.value.truePeak);
const autoRel = computed(() => settings.value.autoRelease);
const reactionLabel = computed(() => reactionText(reactionMode.value, release.value));
</script>

<template>
  <div v-if="!adv" class="ra-param-grid">
    <RaSubTabs :type="type" :adv="adv">
      <template #live>
        <RaLimiterGuardCard :ceiling="ceil" :lookahead="lookahead" :is-bypassed="settings.bypassed" />
      </template>
      <template #main>
        <RaParamSlider :slider="ceilingSlider" @change="handleLimiterCeiling($event)">
          <RaChoiceRow class="ra-target-vol-pills ra-target-vol-pills--grid" button-class="ra-seg-opt-btn ra-seg-opt-btn--tinted" is-two-line
            aria-label="Maximum Scream Ceiling" :options="LimiterPresetUiCatalog.CEILING_CHIPS" :value="ceil" @change="handleLimiterCeiling($event)" />
        </RaParamSlider>
        <div class="ra-param-card">
          <div class="ra-param-card__head">
            <span class="ra-param-card__name"><span>Yell Clamp Reaction &amp; Recovery</span><RaHelpBtn help-key="lim_reaction" /></span>
            <span id="ra-val-lim-reaction" class="ra-param-card__value ra-param-card__value--below">{{ reactionLabel }}</span>
          </div>
          <RaChoiceRow class="ra-lim-reaction-group" button-class="ra-seg-opt-btn ra-seg-opt-btn--tinted" is-two-line
            aria-label="Yell Clamp Reaction &amp; Recovery" :options="REACTION_CHOICES" :value="reactionMode" @change="setLimiterReaction($event)" />
          <div class="ra-form-hint ra-param-note">
            {{ reactionMode === LimiterUiConstants.REACTION_FAST ? 'Instantly resets after a loud yell so following quiet words are not swallowed.' : 'Gently fades out after sustained loud speech for seamless radio tone.' }}
          </div>
        </div>
      </template>
    </RaSubTabs>
  </div>

  <div v-else class="ra-param-grid">
    <RaSubTabs :type="type" :adv="adv">
      <template #live><RaLimiterLiveCard /></template>
      <template #levels>
        <RaParamSlider :slider="{ ...ceilingSlider, label: 'Ceiling' }" @change="nodeState.ceiling = $event" />
        <RaParamChoice label="True-Peak 4× ISP Guard" help="lim_true_peak" :text="truePeak ? 'Enabled' : 'Sample Only'"
          :options="[{ value: true, label: 'True-Peak On' }, { value: false, label: 'Off' }]" :value="truePeak"
          @change="applyPopupToggle('truePeak', $event)" />
      </template>
      <template #timing>
        <RaParamSlider :slider="{
          id: 'ra-val-lim-rel', label: 'Release Time', help: 'lim_release', value: release,
          min: LimiterUiConstants.MIN_RELEASE_MS, max: LimiterUiConstants.MAX_RELEASE_MS, step: 5,
          text: `${release.toFixed(0)} ms`
        }" @change="nodeState.release = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-lim-la', label: 'Look-ahead', help: 'lim_lookahead', value: lookahead,
          min: LimiterUiConstants.MIN_LOOKAHEAD_MS, max: LimiterUiConstants.MAX_LOOKAHEAD_MS, step: 0.1,
          text: `${lookahead.toFixed(1)} ms`
        }" @change="nodeState.lookahead = $event" />
        <RaParamSlider :slider="{
          id: 'ra-val-lim-hold', label: 'Peak Hold Time', help: 'lim_hold', value: holdMs,
          min: LimiterUiConstants.MIN_HOLD_MS, max: LimiterUiConstants.MAX_HOLD_MS, step: 0.05,
          text: `${holdMs.toFixed(2)} ms`
        }" @change="nodeState.holdMs = $event" />
        <RaParamChoice label="Adaptive Release (PDR)" help="lim_auto_release"
          :options="[{ value: true, label: 'On (Adaptive)' }, { value: false, label: 'Off (Fixed)' }]" :value="autoRel"
          @change="applyPopupToggle('autoRelease', $event)" />
      </template>
    </RaSubTabs>
  </div>
</template>
