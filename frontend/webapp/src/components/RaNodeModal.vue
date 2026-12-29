<script setup lang="ts">
import { computed } from 'vue';
import type { Component } from 'vue';
import type { ConfigMode, NodeId } from '../types/pipeline';
import { eqPresetState } from '../workstation/eqPresetStore';
import {
  applyNodePopup,
  cancelNodePopup,
  onPopupBodyMutated,
  popupTitle,
  setNodeConfigMode,
  togglePopupBypass,
} from '../workstation/wsPopup';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import { isTightDialog } from '../workstation/windowLayout';
import { popup, reviewHref } from '../workstation/wsState';
import { popupRecordLabel, recording, toggleRecord } from '../workstation/abRecording';
import RaAppDialog from './RaAppDialog.vue';
import RaEqPresetBar from './RaEqPresetBar.vue';
import RaEqSpectrumSwitches from './RaEqSpectrumSwitches.vue';
import RaNodeDelayLine from './RaNodeDelayLine.vue';
import RaNodePresetBar from './RaNodePresetBar.vue';
import RaTabRow, { type TabItem } from './RaTabRow.vue';
import RaPanelAec from './panels/RaPanelAec.vue';
import RaPanelAncFilter from './panels/RaPanelAncFilter.vue';
import RaPanelAncInput from './panels/RaPanelAncInput.vue';
import RaPanelComp from './panels/RaPanelComp.vue';
import RaPanelDenoise from './panels/RaPanelDenoise.vue';
import RaPanelEq from './panels/RaPanelEq.vue';
import RaPanelGate from './panels/RaPanelGate.vue';
import RaPanelHpf from './panels/RaPanelHpf.vue';
import RaPanelInput from './panels/RaPanelInput.vue';
import RaPanelOutput from './panels/RaPanelOutput.vue';
import RaPanelLimiter from './panels/RaPanelLimiter.vue';
import RaPanelSpeechGate from './panels/RaPanelSpeechGate.vue';

/** What the dialog of one node consists of, and how it differs from the others. */
interface NodeDialog {
  panel: Component;
  /** A preset row of its own instead of the common one; it stays when a preset redraws the panel. */
  presetBar?: Component;
  /** More switches in the header. */
  headerExtras?: Component;
  /** A wider window. */
  isWide?: boolean;
  /** True while OK has to wait. */
  isBusy?: () => boolean;
}

const PANELS: Record<NodeId, NodeDialog> = {
  input: { panel: RaPanelInput },
  output: { panel: RaPanelOutput },
  anc_input: { panel: RaPanelAncInput },
  anc_filter: { panel: RaPanelAncFilter },
  aec: { panel: RaPanelAec },
  gate: { panel: RaPanelGate },
  speech_gate: { panel: RaPanelSpeechGate },
  denoise: { panel: RaPanelDenoise },
  hpf: { panel: RaPanelHpf },
  comp: { panel: RaPanelComp },
  eq: { panel: RaPanelEq, presetBar: RaEqPresetBar, headerExtras: RaEqSpectrumSwitches, isWide: true, isBusy: () => eqPresetState.busy },
  limiter: { panel: RaPanelLimiter },
};

const entry = computed(() => (popup.nodeType ? PANELS[popup.nodeType] : null));
const isAdv = computed(() => popup.configMode === 'adv');
const isOpen = computed(() => Boolean(popup.nodeType) && showsGraph(activeTab.value));
const MODE_TABS: readonly TabItem<ConfigMode>[] = [
  { id: 'basic', label: 'Basic', elementId: 'ra-btn-mode-basic', controls: 'ra-popup-node-body' },
  { id: 'adv', label: 'Advanced', elementId: 'ra-btn-mode-adv', controls: 'ra-popup-node-body' },
];
</script>

<template>
  <RaAppDialog id="ra-node-modal" class="ra-modal--node" :class="{ 'is-compact': isTightDialog }" :open="isOpen" title-id="ra-popup-node-title"
    window-id="ra-node-modal-window" :window-class="{ 'ra-modal__window--node': true, 'ra-modal__window--wide': Boolean(entry?.isWide) }"
    :header-class="{ 'has-spectrum-switch': Boolean(entry?.headerExtras) }" close-title="Cancel changes" @close="cancelNodePopup()">
    <template #heading>
      <div class="ra-modal__title-group">
        <span id="ra-popup-node-title" class="ra-modal__title">{{ popupTitle() }}</span>
        <button id="ra-popup-bypass-btn" class="ra-modal__bypass" :class="{ 'is-bypassed': popup.tempState?.bypassed }"
          role="switch" aria-label="Node" :aria-checked="!popup.tempState?.bypassed" @click="togglePopupBypass()">
          {{ popup.tempState?.bypassed ? 'Off' : 'On' }}
        </button>
        <button id="ra-popup-rec-btn" class="ra-pill-btn ra-pill-btn--record" :class="{ 'is-recording': recording.isRecording }"
          title="Record Raw Mic vs. this monitored node without leaving the popup" @click="toggleRecord()">
          <span class="ra-pill-btn__dot"></span>
          <span id="ra-popup-rec-label">{{ popupRecordLabel }}</span>
        </button>
        <a id="ra-popup-review-btn" class="ra-pill-btn ra-pill-btn--review" :href="reviewHref" title="Open in Compare: hear before and after the filters">Compare ↗</a>
        <component :is="entry.headerExtras" v-if="entry?.headerExtras" />
      </div>
    </template>

    <RaTabRow id="ra-popup-mode-toggle" class="ra-mode-tabs" aria-label="Detail level" :tabs="MODE_TABS" :active="popup.configMode" tab-class="ra-mode-tabs__tab" @select="setNodeConfigMode" />

    <div id="ra-popup-node-body" class="ra-modal__body" role="tabpanel" :aria-labelledby="isAdv ? 'ra-btn-mode-adv' : 'ra-btn-mode-basic'" @input="onPopupBodyMutated()" @change="onPopupBodyMutated()">
      <template v-if="popup.nodeType && popup.tempState && entry">
        <!-- Not keyed: an open name field stays when a preset or the mode redraws the panel. -->
        <component :is="entry.presetBar" v-if="entry.presetBar" :state="popup.tempState" :adv="isAdv" />
        <RaNodePresetBar v-else :key="`preset-${popup.renderKey}`" :type="popup.nodeType" :state="popup.tempState" />
        <component
          :is="entry.panel"
          :key="`${popup.nodeType}-${popup.configMode}-${popup.renderKey}`"
          :type="popup.nodeType"
          :node-state="popup.tempState"
          :adv="isAdv"
        />
      </template>
    </div>

    <div class="ra-modal__footer">
      <RaNodeDelayLine :type="popup.nodeType" :adv="isAdv" />
      <button type="button" class="ra-btn ra-btn--secondary" @click="cancelNodePopup()">Cancel</button>
      <button type="button" class="ra-btn ra-btn--primary" :disabled="entry?.isBusy?.()" @click="applyNodePopup()">OK</button>
    </div>
  </RaAppDialog>
</template>
