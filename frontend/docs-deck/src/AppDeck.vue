<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { loadDeckEnvelope, type StandardizedDeckEnvelope } from './api/deckLoader';
import { useDeckRouter } from './composables/useDeckRouter';
import { DECK_TITLE } from './deckTitle';
import PageMain from './pages/PageMain.vue';
import PageMilestoneDetail from './pages/PageMilestoneDetail.vue';
import PageMilestones from './pages/PageMilestones.vue';
import PageModuleFlow from './pages/PageModuleFlow.vue';
import PagePhaseDetail from './pages/PagePhaseDetail.vue';
import PageUmlGraph from './pages/PageUmlGraph.vue';
import type { DeckPageId } from './types/deck';

const { nav, navigate } = useDeckRouter();
const envelope = ref<StandardizedDeckEnvelope | null>(null);
const loadError = ref('');

const TABS: ReadonlyArray<{ id: DeckPageId; label: string }> = [
  { id: 'main', label: '1. Main Phases' },
  { id: 'phase', label: '2. Phase Detail' },
  { id: 'milestones', label: '3. Milestones' },
  { id: 'milestone', label: '4. Milestone Detail' },
  { id: 'uml', label: '5. UML & Function CFG' },
  { id: 'module', label: '6. Module Flow' },
];

onMounted(async () => {
  try {
    envelope.value = await loadDeckEnvelope();
  } catch (err) {
    loadError.value = `Failed to load deck bundles: ${String(err)}`;
  }
});
</script>

<template>
  <div class="ra-app-root ra-deck-shell">
    <nav class="ra-deck-nav">
      <div class="ra-flex-row">
        <strong>{{ DECK_TITLE }}</strong>
      </div>
      <div class="ra-deck-tabs">
        <button
          v-for="tab in TABS"
          :key="tab.id"
          type="button"
          class="ra-btn ra-btn--sm"
          :class="{ 'ra-btn--primary': nav.page === tab.id }"
          @click="navigate({ page: tab.id, p: nav.p, m: nav.m, mod: nav.mod, cls: nav.cls, fn: nav.fn })"
        >
          {{ tab.label }}
        </button>
      </div>
    </nav>

    <main class="ra-deck-content">
      <div v-if="loadError" class="ra-deck-card">{{ loadError }}</div>
      <div v-else-if="!envelope" class="ra-deck-card">Loading AST/CFG & Plan bundles...</div>
      <template v-else>
        <PageMain
          v-if="nav.page === 'main'"
          :phases="envelope.phases"
          :metadata="envelope.metadata"
          @navigate="navigate"
        />
        <PagePhaseDetail
          v-else-if="nav.page === 'phase'"
          :phases="envelope.phases"
          :milestones="envelope.milestones"
          :selected-phase-id="nav.p"
          @navigate="navigate"
        />
        <PageMilestones
          v-else-if="nav.page === 'milestones'"
          :milestones="envelope.milestones"
          :phase-count="envelope.metadata.phase_count"
          @navigate="navigate"
        />
        <PageMilestoneDetail
          v-else-if="nav.page === 'milestone'"
          :milestones="envelope.milestones"
          :selected-id="nav.m"
          :tab="nav.tab"
          :classes="envelope.classes"
          @navigate="navigate"
        />
        <PageUmlGraph
          v-else-if="nav.page === 'uml'"
          :classes="envelope.classes"
          :edges="envelope.edges"
          :selected-class-id="nav.cls"
          :selected-fn-name="nav.fn"
          @navigate="navigate"
        />
        <PageModuleFlow
          v-else
          :modules="envelope.modules"
          :classes="envelope.classes"
          :edges="envelope.edges"
          :selected-mod="nav.mod"
          @navigate="navigate"
        />
      </template>
    </main>
  </div>
</template>
