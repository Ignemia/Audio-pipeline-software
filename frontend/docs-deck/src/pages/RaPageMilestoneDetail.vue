<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge } from '@shared/index';
import RaPlanView from '../components/RaPlanView.vue';
import RaRichText from '../components/RaRichText.vue';
import { milestoneProgress } from '../components/milestoneProgress';
import { MILESTONE_STATUS } from '../components/milestoneStatus';
import { plainText } from '../components/richTextTokens';
import {
  MILESTONE_TABS,
  type DecodedClass,
  type DeckPageId,
  type MilestoneDetail,
  type MilestoneTabId,
} from '../types/deck';

const props = defineProps<{
  milestones: MilestoneDetail[];
  selectedId?: string;
  tab?: MilestoneTabId;
  task?: string;
  classes: DecodedClass[];
  layerOrder: string[];
}>();

const emit = defineEmits<{
  (
    e: 'navigate',
    target: { page: DeckPageId; m?: string; tab?: MilestoneTabId; task?: string; cls?: string }
  ): void;
}>();

const TAB_LABELS: Readonly<Record<MilestoneTabId, string>> = { progress: 'Progress', plan: 'Plan' };

const activeTab = computed<MilestoneTabId>(() => props.tab ?? MILESTONE_TABS[0]);

/** The named milestone, the first one when none is named, nothing for an unknown name. */
const milestone = computed(() =>
  props.selectedId ? props.milestones.find((m) => m.id === props.selectedId) : props.milestones[0]
);
const progress = computed(() => milestoneProgress(milestone.value?.tasks ?? []));
</script>

<template>
  <div v-if="milestone" class="ra-ctrl-stack">
    <div class="ra-flex-row ra-flex-row--between">
      <select
        class="ra-field-input ra-deck-select"
        aria-label="Milestone"
        :value="milestone.id"
        @change="emit('navigate', { page: 'milestone', m: ($event.target as HTMLSelectElement).value, tab: activeTab })"
      >
        <option v-for="option in milestones" :key="option.id" :value="option.id">{{ option.label }}: {{ plainText(option.title) }}</option>
      </select>
      <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'milestones' })">All Milestones</button>
    </div>

    <section class="ra-deck-hero">
      <div>
        <h2>Milestone {{ milestone.label }} — <RaRichText :text="milestone.title" /></h2>
        <p class="ra-text-dim ra-deck-hero__note"><RaRichText :text="milestone.focus" /></p>
        <p v-if="progress.open" class="ra-text-dim ra-deck-hero__note">Open: {{ progress.open }}</p>
      </div>
      <RaPillBadge
        :label="progress.summary"
        :tone="MILESTONE_STATUS[milestone.status].tone"
      />
    </section>

    <div class="ra-deck-tabs">
      <button
        v-for="entry in MILESTONE_TABS"
        :key="entry"
        type="button"
        class="ra-btn ra-btn--sm"
        :class="{ 'ra-btn--primary': activeTab === entry }"
        :aria-current="activeTab === entry ? 'true' : undefined"
        @click="emit('navigate', { page: 'milestone', m: milestone.id, tab: entry })"
      >
        {{ TAB_LABELS[entry] }}
      </button>
    </div>

    <RaPlanView
      v-if="activeTab === 'plan'"
      :milestone-id="milestone.id"
      :code-classes="classes"
      :layer-order="layerOrder"
      :task="task"
      @pick-task="emit('navigate', { page: 'milestone', m: milestone.id, tab: 'plan', task: $event })"
      @open-uml="emit('navigate', { page: 'uml', cls: $event })"
    />

    <div v-else class="ra-deck-grid">
      <article v-for="task in milestone.tasks" :key="task.id" class="ra-deck-card">
        <div class="ra-flex-row ra-flex-row--between">
          <strong>{{ task.id }}: <RaRichText :text="task.title" /></strong>
          <RaPillBadge
            :label="`${task.done}/${task.total}`"
            :tone="task.total > 0 && task.done === task.total ? 'ok' : 'neutral'"
          />
        </div>
        <ul class="ra-task-list">
          <li
            v-for="(deliverable, i) in task.deliverables"
            :key="i"
            class="ra-task-list__item"
            :class="{ 'is-done': deliverable.done }"
          >
            {{ deliverable.done ? '[x]' : '[ ]' }} <RaRichText :text="deliverable.text" />
          </li>
        </ul>
      </article>
    </div>
  </div>
  <div v-else class="ra-deck-card">
    <p>There is no milestone "{{ selectedId }}".</p>
    <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'milestones' })">All Milestones</button>
  </div>
</template>
