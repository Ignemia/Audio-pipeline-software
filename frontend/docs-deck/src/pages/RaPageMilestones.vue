<script setup lang="ts">
import { computed, ref } from 'vue';
import { filter, map } from 'lodash-es';
import RaMilestoneCard from '../components/RaMilestoneCard.vue';
import { MILESTONE_STATUS } from '../components/milestoneStatus';
import type { DeckPageId, MilestoneDetail, MilestoneStatus } from '../types/deck';

const props = defineProps<{
  milestones: MilestoneDetail[];
  phaseCount: number;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; m?: string }): void;
}>();

type StatusFilter = 'all' | MilestoneStatus;

const FILTERS: ReadonlyArray<{ id: StatusFilter; label: string }> = [
  { id: 'all', label: 'All' },
  ...map(MILESTONE_STATUS, (status, id) => ({ id: id as MilestoneStatus, label: status.label })),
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
          :aria-pressed="statusFilter === entry.id"
          @click="statusFilter = entry.id"
        >
          {{ entry.label }}
        </button>
      </div>
    </div>

    <div class="ra-deck-grid">
      <RaMilestoneCard
        v-for="milestone in filtered"
        :key="milestone.id"
        :milestone="milestone"
        @open="emit('navigate', { page: 'milestone', m: $event })"
      />
    </div>
  </div>
</template>
