<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge } from '@shared/index';
import { encodeNavHash } from '../composables/useDeckRouter';
import type { MilestoneDetail } from '../types/deck';
import DeckProgressBar from './DeckProgressBar.vue';
import RichText from './RichText.vue';
import { milestoneProgress } from './milestoneProgress';
import { MILESTONE_STATUS } from './milestoneStatus';

const props = defineProps<{
  milestone: MilestoneDetail;
}>();

const emit = defineEmits<{
  (e: 'open', milestoneId: string): void;
}>();

const progress = computed(() => milestoneProgress(props.milestone.tasks));
</script>

<template>
  <a
    class="ra-deck-card is-clickable"
    :href="encodeNavHash({ page: 'milestone', m: milestone.id })"
    @click.exact.prevent="emit('open', milestone.id)"
  >
    <div class="ra-flex-row ra-flex-row--between">
      <span class="ra-mono">{{ milestone.label }} · {{ milestone.phase_id }}</span>
      <RaPillBadge
        :label="MILESTONE_STATUS[milestone.status].label"
        :tone="MILESTONE_STATUS[milestone.status].tone"
      />
    </div>
    <h4><RichText :text="milestone.title" no-links /></h4>
    <p class="ra-text-dim"><RichText :text="milestone.focus" no-links /></p>
    <span class="ra-mono ra-text-dim">{{ progress.summary }}</span>
    <span v-if="progress.open" class="ra-text-dim">Open: {{ progress.open }}</span>
    <DeckProgressBar :done="progress.done" :total="progress.total" />
  </a>
</template>
