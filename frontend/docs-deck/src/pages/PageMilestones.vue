<script setup lang="ts">
import { computed, ref } from 'vue';
import { filter } from 'lodash-es';
import { RaPillBadge } from '@shared/index';
import type { DeckPageId, MilestoneDetail } from '../types/deck';

const props = defineProps<{
  milestones: MilestoneDetail[];
  phaseCount: number;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; m?: string }): void;
}>();

const statusFilter = ref<'all' | 'done' | 'in_progress' | 'pending'>('all');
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
        <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': statusFilter === 'all' }" @click="statusFilter = 'all'">All</button>
        <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': statusFilter === 'done' }" @click="statusFilter = 'done'">Done</button>
        <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': statusFilter === 'in_progress' }" @click="statusFilter = 'in_progress'">Partial / Review</button>
        <button type="button" class="ra-btn ra-btn--sm" :class="{ 'ra-btn--primary': statusFilter === 'pending' }" @click="statusFilter = 'pending'">Pending</button>
      </div>
    </div>

    <div class="ra-deck-grid">
      <article
        v-for="ms in filtered"
        :key="ms.id"
        class="ra-deck-card is-clickable"
        @click="emit('navigate', { page: 'milestone', m: ms.id })"
      >
        <div class="ra-flex-row" style="justify-content: space-between">
          <span class="ra-mono">{{ ms.label }} · {{ ms.phase_id }}</span>
          <RaPillBadge :label="ms.status" :tone="ms.status === 'done' ? 'ok' : ms.status === 'in_progress' ? 'warn' : 'neutral'" />
        </div>
        <h4>{{ ms.title }}</h4>
        <p class="ra-text-dim">{{ ms.focus }}</p>
        <div class="ra-deck-progress">
          <div class="ra-deck-progress__bar" :style="{ width: `${ms.total_tasks ? (ms.done_tasks / ms.total_tasks) * 100 : 0}%` }" />
        </div>
      </article>
    </div>
  </div>
</template>
