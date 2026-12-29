<script setup lang="ts">
// The list behind "Total delay": every filter with its share, the longest first.
import { computed } from 'vue';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import { delayPartsText, longestFirst, nodeDelayText } from '../workstation/nodeDelays';
import { engineHealth } from '../workstation/statePoll';
import { delayHelp } from '../workstation/statsView';
import { totalDelayText } from '../workstation/statusBarTexts';
import { outputRouting } from '../workstation/wsOutputRouting';
import { globalState, ui } from '../workstation/wsState';
import RaAppDialog from './RaAppDialog.vue';

const rows = computed(() => longestFirst(engineHealth.nodeDelays));
const total = computed(() => totalDelayText(engineHealth.voiceDelayMs, engineHealth.nodeDelays));
const isAdvanced = computed(() => globalState.appMode === 'adv');

/** Close the list. */
function close(): void {
  ui.delayListOpen = false;
}
</script>

<template>
  <RaAppDialog id="ra-delay-list-modal" :open="ui.delayListOpen" title-id="ra-delay-list-title" title="Where the delay comes from"
    window-class="ra-modal__window--list" close-title="Close" @close="close">
    <div class="ra-modal__body ra-delay-list">
      <div v-for="row in rows" :key="row.nodeId" class="ra-delay-list__row">
        <span>{{ NODE_CATALOG_META[row.nodeId]?.title ?? row.nodeId }}</span>
        <span v-if="isAdvanced" class="ra-delay-list__parts">{{ delayPartsText(row) }}</span>
        <b>{{ nodeDelayText(row) }}</b>
      </div>
      <div class="ra-delay-list__row ra-delay-list__row--total"><span>Total delay</span><b id="ra-delay-list-total">{{ total }}</b></div>
      <div class="ra-hint">
        {{ delayHelp(outputRouting.master?.state === 'streaming') }}
        The program that receives your voice adds its own delay.
      </div>
    </div>
  </RaAppDialog>
</template>
