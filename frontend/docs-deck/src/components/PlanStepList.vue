<script setup lang="ts">
import { RaPillBadge } from '@shared/index';
import type { PlanStep } from '../types/plan';

defineProps<{
  steps: PlanStep[];
  activeStep?: string;
  done: boolean;
}>();

const emit = defineEmits<{
  (e: 'select-step', id: string | undefined): void;
}>();
</script>

<template>
  <ol class="ra-plan-steps">
    <li
      v-for="step in steps"
      :key="step.id"
      class="ra-deck-card is-clickable"
      :class="{ 'is-selected': activeStep === step.id }"
      @click="emit('select-step', activeStep === step.id ? undefined : step.id)"
    >
      <div class="ra-flex-row" style="justify-content: space-between">
        <strong>{{ step.id }} · {{ step.title }}</strong>
        <div class="ra-flex-row">
          <RaPillBadge :label="step.layer" tone="accent" />
          <RaPillBadge :label="done ? 'done' : 'open'" :tone="done ? 'ok' : 'neutral'" />
        </div>
      </div>
      <ul class="ra-plan-attr-list">
        <li v-for="f in step.files" :key="f"><code class="ra-plan-mono">{{ f }}</code></li>
      </ul>
      <div v-if="step.tests.length" class="ra-plan-chip-row">
        <span v-for="t in step.tests" :key="t" class="ra-plan-chip">{{ t }}</span>
      </div>
      <code class="ra-plan-mono ra-text-dim">gate: {{ step.gate }}</code>
    </li>
  </ol>
</template>
