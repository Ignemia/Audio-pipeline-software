<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge } from '@shared/index';
import RaMilestoneCard from '../components/RaMilestoneCard.vue';
import RaRichText from '../components/RaRichText.vue';
import { plainText } from '../components/richTextTokens';
import type { DeckPageId, MilestoneDetail, PhaseSummary } from '../types/deck';

const props = defineProps<{
  phases: PhaseSummary[];
  milestones: MilestoneDetail[];
  selectedPhaseId?: string;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; p?: string; m?: string }): void;
}>();

/** The named phase, the first one when none is named, nothing for an unknown name. */
const phase = computed(() =>
  props.selectedPhaseId
    ? props.phases.find((entry) => entry.id === props.selectedPhaseId)
    : props.phases[0]
);
const phaseMilestones = computed(() =>
  phase.value ? props.milestones.filter((milestone) => milestone.phase_id === phase.value?.id) : []
);
</script>

<template>
  <div v-if="phase" class="ra-ctrl-stack">
    <div class="ra-flex-row ra-flex-row--between">
      <select class="ra-field-input ra-deck-select" aria-label="Phase" :value="phase.id" @change="emit('navigate', { page: 'phase', p: ($event.target as HTMLSelectElement).value })">
        <option v-for="option in phases" :key="option.id" :value="option.id">Phase {{ option.number }}: {{ plainText(option.title) }}</option>
      </select>
      <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'main' })">Back to Main Hub</button>
    </div>

    <section class="ra-deck-hero">
      <div>
        <h2>Phase {{ phase.number }}: <RaRichText :text="phase.title" /></h2>
        <p class="ra-deck-hero__goal"><RaRichText :text="phase.goal" /></p>
      </div>
      <RaPillBadge :label="`${phase.done_count}/${phase.total_count} Milestones Complete`" tone="accent" />
    </section>

    <section class="ra-deck-grid">
      <RaMilestoneCard
        v-for="milestone in phaseMilestones"
        :key="milestone.id"
        :milestone="milestone"
        @open="emit('navigate', { page: 'milestone', m: $event })"
      />
    </section>
  </div>
  <div v-else class="ra-deck-card">
    <p>There is no phase "{{ selectedPhaseId }}".</p>
    <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'main' })">Back to Main Hub</button>
  </div>
</template>
