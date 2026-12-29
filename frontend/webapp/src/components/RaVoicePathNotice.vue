<script setup lang="ts">
// Says for as long as it lasts that no wire leads from the microphone to the output: the app then sends silence.
import { computed } from 'vue';
import { VOICE_CUT_TEXT } from '../constants/canvasConstants';
import { GRAPH_TOOL_LABELS, RESET_WIRING_LOSS, RESET_WIRING_QUESTION } from '../constants/contextMenu';
import { computeMasterWiredNodeIds } from '../workstation/wsAudition';
import { resetDefaultWiring } from '../workstation/wsGraph';
import RaConfirmButton from './RaConfirmButton.vue';

const isCut = computed(() => computeMasterWiredNodeIds().length === 0);
</script>

<template>
  <!-- Always there, so that a screen reader speaks the text when it comes. -->
  <div class="ra-voice-cut" role="status">
    <div v-if="isCut" class="ra-voice-cut__note">
      <span>{{ VOICE_CUT_TEXT }}</span>
      <RaConfirmButton class="ra-btn ra-btn--secondary" :label="GRAPH_TOOL_LABELS.resetWiring" :question="RESET_WIRING_QUESTION" :title="RESET_WIRING_LOSS" @confirm="resetDefaultWiring()" />
    </div>
  </div>
</template>
