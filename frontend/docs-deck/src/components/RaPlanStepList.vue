<script setup lang="ts">
import { RaPillBadge } from '@shared/index';
import type { PlanStep } from '../types/plan';

const props = defineProps<{
  steps: PlanStep[];
  activeStep?: string;
  done: boolean;
}>();

const emit = defineEmits<{
  (e: 'select-step', id: string | undefined): void;
}>();

/** Choose a step, or show all again when the chosen one is picked a second time. */
function toggleStep(stepId: string): void {
  emit('select-step', props.activeStep === stepId ? undefined : stepId);
}
</script>

<template>
  <ol class="ra-plan-steps">
    <li
      v-for="step in steps"
      :key="step.id"
      class="ra-deck-card is-clickable"
      :class="{ 'is-selected': activeStep === step.id }"
      role="button"
      tabindex="0"
      :aria-pressed="activeStep === step.id"
      @click="toggleStep(step.id)"
      @keydown.enter="toggleStep(step.id)"
      @keydown.space.prevent="toggleStep(step.id)"
    >
      <div class="ra-flex-row ra-flex-row--between">
        <strong>{{ step.id }} · {{ step.title }}</strong>
        <div class="ra-flex-row">
          <RaPillBadge :label="step.layer" tone="accent" />
          <RaPillBadge :label="done ? 'done' : 'open'" :tone="done ? 'ok' : 'neutral'" />
        </div>
      </div>
      <ul class="ra-plan-attr-list">
        <li v-for="file in step.files" :key="file"><code class="ra-plan-mono">{{ file }}</code></li>
      </ul>
      <div v-if="step.tests.length" class="ra-plan-chip-row">
        <span v-for="testId in step.tests" :key="testId" class="ra-plan-chip">{{ testId }}</span>
      </div>
      <code class="ra-plan-mono ra-text-dim">gate: {{ step.gate }}</code>
    </li>
  </ol>
</template>
