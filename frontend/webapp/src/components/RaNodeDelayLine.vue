<script setup lang="ts">
// How much the filter of this dialog adds to the delay of the voice. Nothing while the app does not say.
import { computed } from 'vue';
import type { NodeId } from '../types/pipeline';
import { delayPartsText, nodeDelayText } from '../workstation/nodeDelays';
import { engineHealth } from '../workstation/statePoll';

const props = defineProps<{ type: NodeId | null; adv: boolean }>();
const HELP = 'How much later your voice arrives because of this filter, with the saved settings. It changes after OK.';
const PARTS_HELP = `${HELP} Own: the filter looks ahead. Waiting: it collects enough sound first. Computing: your PC calculates.`;
const row = computed(() => engineHealth.nodeDelays.find((entry) => entry.nodeId === props.type));
</script>

<template>
  <div v-if="row" id="ra-delay-line" class="ra-delay-line" tabindex="0" :title="adv ? PARTS_HELP : HELP">
    Estimated filter delay <b>{{ nodeDelayText(row) }}</b>
    <span v-if="adv" class="ra-delay-line__parts">{{ delayPartsText(row) }}</span>
  </div>
</template>
