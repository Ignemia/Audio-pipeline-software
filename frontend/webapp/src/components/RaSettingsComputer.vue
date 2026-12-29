<script setup lang="ts">
// "Your PC": the parts the app found and the class they make.
import { computed } from 'vue';
import { cardText, lowMemoryText, memoryText, processorText, TIER_NAMES, UNKNOWN_PART } from '../constants/hardwareTexts';
import { hardwareStore } from '../workstation/hardwareStore';
import RaHardwareHint from './RaHardwareHint.vue';

const report = computed(() => hardwareStore.report);
const cards = computed(() => (report.value?.graphics ?? []).map((card) => cardText(card.name || UNKNOWN_PART, card.memoryMb)));
const lowMemory = computed(() => report.value?.warnings.find((warning) => warning.id === 'low_ram'));
</script>

<template>
  <div class="ra-settings__group">
    <div class="ra-settings__title">Your PC</div>
    <div v-if="report?.state === 'checking'" class="ra-computer">Looking at your PC…</div>
    <div v-else-if="report?.state === 'ready'" class="ra-computer">
      <div class="ra-computer__row"><span>Class</span><b id="ra-computer-tier">{{ report.tier ? TIER_NAMES[report.tier] : UNKNOWN_PART }}</b></div>
      <div class="ra-computer__row"><span>Processor</span><b>{{ processorText(report.processorName, report.cores) }}</b></div>
      <div class="ra-computer__row"><span>Graphics</span><b><span v-for="(card, index) in cards" :key="index" class="ra-computer__card">{{ card }}</span><template v-if="cards.length === 0">{{ report.graphicsKnown ? 'None found' : UNKNOWN_PART }}</template></b></div>
      <div class="ra-computer__row"><span>Memory</span><b>{{ memoryText(report.memoryMb) }}</b></div>
    </div>
    <div v-else class="ra-computer">The app could not read the parts of this PC. Everything else works as usual.</div>
    <RaHardwareHint v-if="lowMemory" :text="lowMemoryText(lowMemory.memoryGb)" />
    <div class="ra-hint">The class is only a rough guide and changes nothing. AI Denoise tells you when a model is too heavy for this PC.</div>
  </div>
</template>
