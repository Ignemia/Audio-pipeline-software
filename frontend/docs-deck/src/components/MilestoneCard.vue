<script setup lang="ts">
import { RaPillBadge, type PillTone } from '@shared/index';
import type { MilestoneDetail } from '../types/deck';
import DeckProgressBar from './DeckProgressBar.vue';

defineProps<{
  milestone: MilestoneDetail;
}>();

const emit = defineEmits<{
  (e: 'open', milestoneId: string): void;
}>();

const STATUS_TONE: Record<MilestoneDetail['status'], PillTone> = {
  done: 'ok',
  in_progress: 'warn',
  pending: 'neutral',
};
</script>

<template>
  <article class="ra-deck-card is-clickable" @click="emit('open', milestone.id)">
    <div class="ra-flex-row" style="justify-content: space-between">
      <span class="ra-mono">{{ milestone.label }} · {{ milestone.phase_id }}</span>
      <RaPillBadge :label="milestone.status" :tone="STATUS_TONE[milestone.status]" />
    </div>
    <h4>{{ milestone.title }}</h4>
    <p class="ra-text-dim">{{ milestone.focus }}</p>
    <span class="ra-mono ra-text-dim">Tasks: {{ milestone.done_tasks }} / {{ milestone.total_tasks }}</span>
    <DeckProgressBar :done="milestone.done_tasks" :total="milestone.total_tasks" />
  </article>
</template>
