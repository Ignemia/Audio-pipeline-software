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

const NON_TECH_OUTCOMES: Record<number, string> = {
  1: 'Establishes reliable local workstation startup, automated persistence of user audio preferences, and instant feedback controls between the desktop UI and the audio engine.',
  2: 'Delivers real hardware microphone/headphone selection, ultra-low-latency browser monitoring, signal safety wiring, and side-by-side Raw vs. Processed A/B auditioning.',
  3: 'Brings studio vocal clarity: automatic speaker echo cancellation (AEC), responsive noise gating against room hum, whisper boosting compression, and brickwall clip prevention.',
  4: 'Adds surgical tone sculpting with live 80-bar voice spectrum metering and neural/dual-mic noise separation for loud mechanical keyboards or construction ambiance.',
  5: 'Unlocks custom graph reordering, safe sandbox scripting, AI agent control over MCP, virtual cable auto-setup, and standalone desktop packaging.',
};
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
        <p style="margin-top: 8px; line-height: 1.55">{{ NON_TECH_OUTCOMES[phase.number] ?? phase.goal }}</p>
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
          <strong>Milestone {{ String(ms.number).padStart(2, '0') }}</strong>
          <RaPillBadge :label="ms.status" :tone="ms.status === 'done' ? 'ok' : ms.status === 'in_progress' ? 'warn' : 'neutral'" />
        </div>
        <h4>{{ ms.title }}</h4>
        <p class="ra-text-dim">{{ ms.focus }}</p>
        <span class="ra-mono ra-text-dim">Tasks: {{ ms.done_tasks }} / {{ ms.total_tasks }}</span>
      </article>
    </section>
  </div>
</template>
