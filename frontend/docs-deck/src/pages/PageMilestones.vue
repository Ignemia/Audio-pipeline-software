<script setup lang="ts">
import { computed, ref } from 'vue';
import { filter } from 'lodash-es';
import MilestoneCard from '../components/MilestoneCard.vue';
import type { DeckPageId, MilestoneDetail } from '../types/deck';

const props = defineProps<{
  milestones: MilestoneDetail[];
  phaseCount: number;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; m?: string }): void;
}>();

type StatusFilter = 'all' | 'done' | 'in_progress' | 'pending';

const FILTERS: ReadonlyArray<{ id: StatusFilter; label: string }> = [
  { id: 'all', label: 'All' },
  { id: 'done', label: 'Done' },
  { id: 'in_progress', label: 'Partial / Review' },
  { id: 'pending', label: 'Pending' },
];

const statusFilter = ref<StatusFilter>('all');
const filtered = computed(() =>
  statusFilter.value === 'all'
    ? props.milestones
    : filter(props.milestones, { status: statusFilter.value })
);
</script>

<template>
  <div class="ra-ctrl-stack">
    <div class="ra-deck-hero">
      <div>
        <h2>Milestone Overview (All {{ milestones.length }})</h2>
        <p class="ra-text-dim">Vertical-slice progression across Phases 1–{{ phaseCount }}.</p>
      </div>
      <div class="ra-flex-row">
        <button
          v-for="entry in FILTERS"
          :key="entry.id"
          type="button"
          class="ra-btn ra-btn--sm"
          :class="{ 'ra-btn--primary': statusFilter === entry.id }"
          @click="statusFilter = entry.id"
        >
          {{ entry.label }}
        </button>
      </div>
    </div>

    <div class="ra-deck-grid">
      <MilestoneCard
        v-for="ms in filtered"
        :key="ms.id"
        :milestone="ms"
        @open="emit('navigate', { page: 'milestone', m: $event })"
      />
    </div>
  </div>
</template>
