<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { RaPillBadge, type PillTone } from '@shared/index';
import { loadPlanDocsLazy, type PlanLoadResult } from '../api/planLoader';
import { askedOrFirst } from './askedEntry';
import type { DecodedClass } from '../types/deck';
import type { PlanDoc, PlanStatus } from '../types/plan';
import RaPlanClassCard from './RaPlanClassCard.vue';
import RaPlanClassDiagram from './RaPlanClassDiagram.vue';
import RaPlanSequenceSvg from './RaPlanSequenceSvg.vue';
import RaPlanStepList from './RaPlanStepList.vue';
import RaPlanTestMatrix from './RaPlanTestMatrix.vue';

const props = defineProps<{
  milestoneId: string;
  codeClasses: DecodedClass[];
  layerOrder: string[];
  task?: string;
}>();

const emit = defineEmits<{
  (e: 'open-uml', classId: string): void;
  (e: 'pick-task', taskId: string): void;
}>();

const docs = ref<PlanDoc[]>([]);
const failedFiles = ref<string[]>([]);
const doc = computed<PlanDoc | null>(
  () => askedOrFirst(docs.value, (plan) => plan.task_id, props.task) ?? null
);
const state = ref<LoadState>('loading');
const selected = ref<string | undefined>(undefined);
const activeStep = ref<string | undefined>(undefined);

type LoadState = 'loading' | 'ready' | 'none' | 'error';

const STATUS_TONE: Record<PlanStatus, PillTone> = {
  plan: 'accent',
  plan_review: 'accent',
  approved: 'accent',
  implementing: 'warn',
  done: 'ok',
};

/** What to show after a load: the plans, an error when every file failed, or nothing to show. */
function loadStateOf(result: PlanLoadResult): LoadState {
  if (result.docs.length > 0) return 'ready';
  return result.failed.length > 0 ? 'error' : 'none';
}

/** Choose the first new class of the shown plan and no step. */
function resetSelection(): void {
  const added = doc.value?.classes.find((cls) => cls.change === 'new');
  selected.value = added?.name ?? doc.value?.classes[0]?.name;
  activeStep.value = undefined;
}

/** Load the plans of the chosen milestone; also run again by "Try again". */
async function loadPlans(): Promise<void> {
  const id = props.milestoneId;
  /** False once another milestone was chosen while this one loaded. */
  const isCurrent = (): boolean => props.milestoneId === id;
  state.value = 'loading';
  failedFiles.value = [];
  selected.value = undefined;
  activeStep.value = undefined;
  try {
    const result = await loadPlanDocsLazy(id);
    if (!isCurrent()) return;
    docs.value = result.docs;
    failedFiles.value = result.failed;
    state.value = loadStateOf(result);
    resetSelection();
  } catch {
    if (!isCurrent()) return;
    docs.value = [];
    state.value = 'error';
  }
}

watch(() => props.milestoneId, loadPlans, { immediate: true });

// another plan of the same milestone was chosen: select one of its classes
watch(() => doc.value?.task_id, resetSelection);

const codeIdByName = computed(() => {
  const map = new Map<string, string>();
  for (const cls of props.codeClasses) if (!map.has(cls.name)) map.set(cls.name, cls.id);
  return map;
});
const inCode = computed<ReadonlySet<string>>(() => new Set(codeIdByName.value.keys()));
const selectedClass = computed(() => doc.value?.classes.find((cls) => cls.name === selected.value));
const statusTone = computed<PillTone>(() => (doc.value ? STATUS_TONE[doc.value.status] : 'accent'));
</script>

<template>
  <div v-if="state === 'loading'" class="ra-deck-card">Loading plan data…</div>
  <div v-else-if="state === 'none'" class="ra-deck-card">No plan data for this milestone (docs/deck_data/plans/).</div>
  <div v-else-if="state === 'ready' && !doc && failedFiles.length === 0" class="ra-deck-card" role="alert">
    <span>There is no plan "{{ task }}" for this milestone. </span>
    <button v-for="plan in docs" :key="plan.task_id" type="button" class="ra-btn ra-btn--sm" @click="emit('pick-task', plan.task_id)">
      {{ plan.task_id }} · {{ plan.status }}
    </button>
  </div>
  <div v-else-if="state === 'error' || !doc" class="ra-deck-card" role="alert">
    <span>Plan data failed to load.</span>
    <button type="button" class="ra-btn ra-btn--sm" @click="loadPlans">Try again</button>
  </div>
  <div v-else class="ra-ctrl-stack">
    <div v-if="failedFiles.length > 0" class="ra-deck-card ra-text-dim">Some plan files failed to load: {{ failedFiles.join(', ') }}</div>
    <div v-if="docs.length > 1" class="ra-plan-chip-row">
      <button
        v-for="plan in docs"
        :key="plan.task_id"
        type="button"
        class="ra-btn ra-btn--sm"
        :class="{ 'ra-btn--primary': plan.task_id === doc.task_id }"
        :aria-current="plan.task_id === doc.task_id ? 'true' : undefined"
        @click="emit('pick-task', plan.task_id)"
      >
        {{ plan.task_id }} · {{ plan.status }}
      </button>
    </div>
    <section class="ra-deck-card">
      <div class="ra-flex-row ra-flex-row--between">
        <strong>{{ doc.task_id }} · {{ doc.title }}</strong>
        <div class="ra-flex-row">
          <RaPillBadge :label="`v${doc.version}`" tone="neutral" />
          <RaPillBadge :label="doc.status" :tone="statusTone" />
        </div>
      </div>
      <p>{{ doc.summary }}</p>
      <code class="ra-plan-mono ra-text-dim">{{ doc.source_md }}</code>
      <div class="ra-plan-chip-row">
        <a v-for="source in doc.research" :key="source.id" class="ra-plan-chip" :href="source.url" target="_blank" rel="noopener">[{{ source.id }}] {{ source.label }}</a>
      </div>
    </section>

    <section class="ra-deck-card">
      <h3 class="ra-heading">Class diagram</h3>
      <span class="ra-text-dim">◇ composes · △ inherits/implements · ⇢ uses · click a box for its interface</span>
      <RaPlanClassDiagram :classes="doc.classes" :relations="doc.relations" :layer-order="layerOrder" :selected="selected" :in-code="inCode" @select="selected = $event" />
    </section>

    <RaPlanClassCard v-if="selectedClass" :cls="selectedClass" :code-class-id="codeIdByName.get(selectedClass.name)" @open-uml="emit('open-uml', $event)" />

    <section v-for="seq in doc.sequences" :key="seq.id" class="ra-deck-card">
      <h3 class="ra-heading">Sequence · {{ seq.title }}</h3>
      <RaPlanSequenceSvg :sequence="seq" />
    </section>

    <section class="ra-deck-card">
      <h3 class="ra-heading">Implementation steps</h3>
      <RaPlanStepList :steps="doc.steps" :active-step="activeStep" :done="doc.status === 'done'" @select-step="activeStep = $event" />
    </section>

    <section class="ra-deck-card">
      <h3 class="ra-heading">Tests</h3>
      <RaPlanTestMatrix :tests="doc.tests" :steps="doc.steps" :active-step="activeStep" @select-step="activeStep = $event" />
    </section>

    <section class="ra-deck-card">
      <h3 class="ra-heading">Decisions</h3>
      <ul class="ra-plan-attr-list">
        <li v-for="decision in doc.decisions" :key="decision.id"><strong>{{ decision.id }}</strong> — {{ decision.text }}</li>
      </ul>
    </section>
  </div>
</template>
