<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge } from '@shared/index';
import type { DeckPageId, MilestoneDetail, PhaseSummary } from '../types/deck';

const props = defineProps<{
  phases: PhaseSummary[];
  milestones: MilestoneDetail[];
  selectedPhaseId?: string;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; p?: string; m?: string }): void;
}>();

const phase = computed(
  () => props.phases.find((x) => x.id === props.selectedPhaseId) ?? props.phases[0]
);
const phaseMilestones = computed(() =>
  phase.value ? props.milestones.filter((m) => m.phase_id === phase.value.id) : []
);
</script>

<template>
  <div v-if="phase" class="ra-ctrl-stack">
    <div class="ra-flex-row" style="justify-content: space-between">
      <select class="ra-field-input" style="max-width: 340px" :value="phase.id" @change="emit('navigate', { page: 'phase', p: ($event.target as HTMLSelectElement).value })">
        <option v-for="ph in phases" :key="ph.id" :value="ph.id">Phase {{ ph.number }}: {{ ph.title }}</option>
      </select>
      <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'main' })">Back to Main Hub</button>
    </div>

    <section class="ra-deck-hero">
      <div>
        <h2>Phase {{ phase.number }}: {{ phase.title }}</h2>
        <p style="margin-top: 8px; line-height: 1.55">{{ phase.goal }}</p>
      </div>
      <RaPillBadge :label="`${phase.done_count}/${phase.total_count} Milestones Complete`" tone="accent" />
    </section>

    <section class="ra-deck-grid">
      <article
        v-for="ms in phaseMilestones"
        :key="ms.id"
        class="ra-deck-card is-clickable"
        @click="emit('navigate', { page: 'milestone', m: ms.id })"
      >
        <div class="ra-flex-row" style="justify-content: space-between">
          <strong>Milestone {{ ms.label }}</strong>
          <RaPillBadge :label="ms.status" :tone="ms.status === 'done' ? 'ok' : ms.status === 'in_progress' ? 'warn' : 'neutral'" />
        </div>
        <h4>{{ ms.title }}</h4>
        <p class="ra-text-dim">{{ ms.focus }}</p>
        <span class="ra-mono ra-text-dim">Tasks: {{ ms.done_tasks }} / {{ ms.total_tasks }}</span>
      </article>
    </section>
  </div>
</template>
