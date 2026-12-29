<script setup lang="ts">
import { RaPillBadge, type PillTone } from '@shared/index';
import RaDeckProgressBar from '../components/RaDeckProgressBar.vue';
import RaRichText from '../components/RaRichText.vue';
import { encodeNavHash } from '../composables/useDeckRouter';
import { DECK_TITLE } from '../deckTitle';
import type { DeckMetadata, DeckPageId, PhaseSummary } from '../types/deck';

defineProps<{
  phases: PhaseSummary[];
  metadata: DeckMetadata;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; p?: string }): void;
}>();

/** Green when every milestone of the phase is done, orange when some are. */
function phaseTone(phase: PhaseSummary): PillTone {
  if (phase.done_count === phase.total_count && phase.total_count > 0) return 'ok';
  return phase.done_count > 0 ? 'warn' : 'neutral';
}
</script>

<template>
  <div class="ra-ctrl-stack">
    <section class="ra-deck-hero">
      <div>
        <h2>{{ DECK_TITLE }}</h2>
        <p class="ra-text-dim">
          Documentation of the app as of the last commit: {{ metadata.phase_count }} phases,
          {{ metadata.milestone_count }} milestones, the classes, a flowchart for every function
          and the data flow between modules.
        </p>
        <div class="ra-flex-row ra-flex-row--below">
          <RaPillBadge :label="`${metadata.phase_count} Phases`" tone="accent" />
          <RaPillBadge :label="`${metadata.milestone_count} Milestones`" tone="ok" />
          <RaPillBadge :label="`${metadata.class_count} Classes`" tone="neutral" />
          <RaPillBadge :label="`${metadata.module_count} Modules`" tone="neutral" />
          <RaPillBadge :label="`${metadata.edge_count} Class relations`" tone="neutral" />
        </div>
      </div>
    </section>

    <section class="ra-deck-grid">
      <a
        v-for="phase in phases"
        :key="phase.id"
        class="ra-deck-card is-clickable"
        :href="encodeNavHash({ page: 'phase', p: phase.id })"
        @click.exact.prevent="emit('navigate', { page: 'phase', p: phase.id })"
      >
        <div class="ra-flex-row ra-flex-row--between">
          <strong>Phase {{ phase.number }}</strong>
          <RaPillBadge
            :label="`${phase.done_count} / ${phase.total_count} Done`"
            :tone="phaseTone(phase)"
          />
        </div>
        <h3><RaRichText :text="phase.title" no-links /></h3>
        <p class="ra-text-dim"><RaRichText :text="phase.goal" no-links /></p>
        <RaDeckProgressBar :done="phase.done_count" :total="phase.total_count" />
      </a>
    </section>
  </div>
</template>
