<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge } from '@shared/index';
import type { PlanStep, PlanTest } from '../types/plan';

const props = defineProps<{
  tests: PlanTest[];
  steps: PlanStep[];
  activeStep?: string;
}>();

const emit = defineEmits<{
  (e: 'select-step', id: string | undefined): void;
}>();

const visible = computed(() => {
  const step = props.steps.find((entry) => entry.id === props.activeStep);
  if (!step) return props.tests;
  const ids = new Set(step.tests);
  return props.tests.filter((test) => ids.has(test.id));
});

const writtenCount = computed(() => props.tests.filter((test) => test.status === 'written').length);
</script>

<template>
  <div class="ra-ctrl-stack">
    <div class="ra-flex-row ra-flex-row--between">
      <span class="ra-text-dim">{{ writtenCount }}/{{ tests.length }} tests written{{ activeStep ? ` · filtered by ${activeStep}` : '' }}</span>
      <select class="ra-field-input ra-deck-select ra-deck-select--short" aria-label="Show the tests of one step" :value="activeStep ?? ''" @change="emit('select-step', ($event.target as HTMLSelectElement).value || undefined)">
        <option value="">All steps</option>
        <option v-for="step in steps" :key="step.id" :value="step.id">{{ step.id }}</option>
      </select>
    </div>
    <table class="ra-plan-table">
      <thead>
        <tr><th>ID</th><th>Test</th><th>Verifies</th><th>Threshold</th><th>Status</th></tr>
      </thead>
      <tbody>
        <tr v-for="plannedTest in visible" :key="plannedTest.id">
          <td><strong>{{ plannedTest.id }}</strong></td>
          <td><code class="ra-plan-mono">{{ plannedTest.file }}::{{ plannedTest.name }}</code></td>
          <td>{{ plannedTest.verifies }}</td>
          <td><code class="ra-plan-mono">{{ plannedTest.threshold }}</code></td>
          <td><RaPillBadge :label="plannedTest.status" :tone="plannedTest.status === 'written' ? 'ok' : 'neutral'" /></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
