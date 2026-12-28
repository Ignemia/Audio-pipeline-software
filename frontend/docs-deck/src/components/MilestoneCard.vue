<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge, type PillTone } from '@shared/index';
import { encodeNavHash } from '../composables/useDeckRouter';
import type { MilestoneDetail } from '../types/deck';
import DeckProgressBar from './DeckProgressBar.vue';
import RichText from './RichText.vue';
import { milestoneProgress } from './milestoneProgress';

const props = defineProps<{
  milestone: MilestoneDetail;
}>();

const emit = defineEmits<{
  (e: 'open', milestoneId: string): void;
}>();

const progress = computed(() => milestoneProgress(props.milestone.tasks));

const STATUS_TONE: Record<MilestoneDetail['status'], PillTone> = {
  done: 'ok',
  in_progress: 'warn',
  pending: 'neutral',
};
</script>

<template>
  <a
    class="ra-deck-card is-clickable"
    :href="encodeNavHash({ page: 'milestone', m: milestone.id })"
    @click.exact.prevent="emit('open', milestone.id)"
  >
    <div class="ra-flex-row ra-flex-row--between">
      <span class="ra-mono">{{ milestone.label }} · {{ milestone.phase_id }}</span>
      <RaPillBadge :label="milestone.status" :tone="STATUS_TONE[milestone.status]" />
    </div>
    <h4><RichText :text="milestone.title" no-links /></h4>
    <p class="ra-text-dim"><RichText :text="milestone.focus" no-links /></p>
    <span class="ra-mono ra-text-dim">{{ progress.summary }}</span>
    <span v-if="progress.open" class="ra-text-dim">Open: {{ progress.open }}</span>
    <DeckProgressBar :done="progress.done" :total="progress.total" />
  </a>
</template>
