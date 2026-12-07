<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { RaPillBadge } from '@shared/index';
import { loadPlanDocLazy } from '../api/planLoader';
import type { DecodedClass } from '../types/deck';
import type { PlanDoc } from '../types/plan';
import PlanClassCard from './PlanClassCard.vue';
import PlanClassDiagram from './PlanClassDiagram.vue';
import PlanSequenceSvg from './PlanSequenceSvg.vue';
import PlanStepList from './PlanStepList.vue';
import PlanTestMatrix from './PlanTestMatrix.vue';

const props = defineProps<{
  milestoneId: string;
  codeClasses: DecodedClass[];
}>();

const emit = defineEmits<{
  (e: 'open-uml', classId: number): void;
}>();

const doc = ref<PlanDoc | null>(null);
const state = ref<'loading' | 'ready' | 'none' | 'error'>('loading');
const selected = ref<string | undefined>(undefined);
const activeStep = ref<string | undefined>(undefined);

watch(
  () => props.milestoneId,
  async (id) => {
    state.value = 'loading';
    selected.value = undefined;
    activeStep.value = undefined;
    try {
      doc.value = await loadPlanDocLazy(id);
      state.value = doc.value ? 'ready' : 'none';
      selected.value = doc.value?.classes.find((c) => c.change === 'new')?.name;
    } catch {
      doc.value = null;
      state.value = 'error';
    }
  },
  { immediate: true }
);

const codeIdByName = computed(() => {
  const map = new Map<string, number>();
  for (const c of props.codeClasses) if (!map.has(c.name)) map.set(c.name, c.id);
  return map;
});
const inCode = computed<ReadonlySet<string>>(() => new Set(codeIdByName.value.keys()));
const selectedClass = computed(() => doc.value?.classes.find((c) => c.name === selected.value));
const statusTone = computed(() => (doc.value?.status === 'done' ? 'ok' : doc.value?.status === 'implementing' ? 'warn' : 'accent'));
</script>

<template>
  <div v-if="state === 'loading'" class="ra-deck-card">Loading plan data…</div>
  <div v-else-if="state === 'none'" class="ra-deck-card">No plan data for this milestone (docs/deck_data/plans/).</div>
  <div v-else-if="state === 'error' || !doc" class="ra-deck-card">Plan data failed to load.</div>
  <div v-else class="ra-ctrl-stack">
    <section class="ra-deck-card">
      <div class="ra-flex-row" style="justify-content: space-between">
        <strong>{{ doc.task_id }} · {{ doc.title }}</strong>
        <div class="ra-flex-row">
          <RaPillBadge :label="`v${doc.version}`" tone="neutral" />
          <RaPillBadge :label="doc.status" :tone="statusTone" />
        </div>
      </div>
      <p>{{ doc.summary }}</p>
      <code class="ra-plan-mono ra-text-dim">{{ doc.source_md }}</code>
      <div class="ra-plan-chip-row">
        <a v-for="r in doc.research" :key="r.id" class="ra-plan-chip" :href="r.url" target="_blank" rel="noopener">[{{ r.id }}] {{ r.label }}</a>
      </div>
    </section>

    <section class="ra-deck-card">
      <strong>Class diagram</strong>
      <span class="ra-text-dim">◇ composes · △ inherits/implements · ⇢ uses · click a box for its interface</span>
      <PlanClassDiagram :classes="doc.classes" :relations="doc.relations" :selected="selected" :in-code="inCode" @select="selected = $event" />
    </section>

    <PlanClassCard v-if="selectedClass" :cls="selectedClass" :code-class-id="codeIdByName.get(selectedClass.name)" @open-uml="emit('open-uml', $event)" />

    <section v-for="seq in doc.sequences" :key="seq.id" class="ra-deck-card">
      <strong>Sequence · {{ seq.title }}</strong>
      <PlanSequenceSvg :sequence="seq" />
    </section>

    <section class="ra-deck-card">
      <strong>Implementation steps</strong>
      <PlanStepList :steps="doc.steps" :active-step="activeStep" :done="doc.status === 'done'" @select-step="activeStep = $event" />
    </section>

    <section class="ra-deck-card">
      <strong>TDD test matrix</strong>
      <PlanTestMatrix :tests="doc.tests" :steps="doc.steps" :active-step="activeStep" @select-step="activeStep = $event" />
    </section>

    <section class="ra-deck-card">
      <strong>Decisions</strong>
      <ul class="ra-plan-attr-list">
        <li v-for="d in doc.decisions" :key="d.id"><strong>{{ d.id }}</strong> — {{ d.text }}</li>
      </ul>
    </section>
  </div>
</template>
