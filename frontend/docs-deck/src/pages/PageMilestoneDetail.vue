<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge } from '@shared/index';
import PlanView from '../components/PlanView.vue';
import type { DecodedClass, DeckPageId, MilestoneDetail, MilestoneTabId } from '../types/deck';

const props = defineProps<{
  milestones: MilestoneDetail[];
  selectedId?: string;
  tab?: MilestoneTabId;
  classes: DecodedClass[];
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; m?: string; tab?: MilestoneTabId; cls?: number }): void;
}>();

const TABS: ReadonlyArray<{ id: MilestoneTabId; label: string }> = [
  { id: 'progress', label: 'Progress' },
  { id: 'plan', label: 'Plan' },
];

const activeTab = computed<MilestoneTabId>(() => props.tab ?? 'progress');

const milestone = computed(
  () => props.milestones.find((m) => m.id === props.selectedId) ?? props.milestones[0]
);
</script>

<template>
  <div v-if="milestone" class="ra-ctrl-stack">
    <div class="ra-flex-row" style="justify-content: space-between">
      <select
        class="ra-field-input"
        style="max-width: 420px"
        :value="milestone.id"
        @change="emit('navigate', { page: 'milestone', m: ($event.target as HTMLSelectElement).value, tab: activeTab })"
      >
        <option v-for="ms in milestones" :key="ms.id" :value="ms.id">{{ ms.label }}: {{ ms.title }}</option>
      </select>
      <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'milestones' })">All Milestones</button>
    </div>

    <section class="ra-deck-hero">
      <div>
        <h2>Milestone {{ milestone.label }} — {{ milestone.title }}</h2>
        <p class="ra-text-dim" style="margin-top: 6px">{{ milestone.focus }}</p>
      </div>
      <RaPillBadge
        :label="`${milestone.done_tasks}/${milestone.total_tasks} Tasks Done`"
        :tone="milestone.status === 'done' ? 'ok' : milestone.status === 'in_progress' ? 'warn' : 'neutral'"
      />
    </section>

    <div class="ra-deck-tabs">
      <button
        v-for="entry in TABS"
        :key="entry.id"
        type="button"
        class="ra-btn ra-btn--sm"
        :class="{ 'ra-btn--primary': activeTab === entry.id }"
        @click="emit('navigate', { page: 'milestone', m: milestone.id, tab: entry.id })"
      >
        {{ entry.label }}
      </button>
    </div>

    <PlanView
      v-if="activeTab === 'plan'"
      :milestone-id="milestone.id"
      :code-classes="classes"
      @open-uml="emit('navigate', { page: 'uml', cls: $event })"
    />

    <div v-else class="ra-deck-grid">
      <article v-for="task in milestone.tasks" :key="task.id" class="ra-deck-card">
        <div class="ra-flex-row" style="justify-content: space-between">
          <strong>{{ task.id }}: {{ task.title }}</strong>
          <RaPillBadge
            :label="`${task.done}/${task.total}`"
            :tone="task.total > 0 && task.done === task.total ? 'ok' : 'neutral'"
          />
        </div>
        <ul style="padding-left: 16px; display: flex; flex-direction: column; gap: 4px; font-size: 12px">
          <li
            v-for="(d, i) in task.deliverables"
            :key="i"
            :style="{ color: d.done ? 'var(--ra-success)' : 'var(--ra-text-muted)' }"
          >
            {{ d.done ? '[x]' : '[ ]' }} {{ d.text }}
          </li>
        </ul>
      </article>
    </div>
  </div>
</template>
