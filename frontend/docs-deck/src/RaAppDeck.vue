<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { loadDeckEnvelope, type StandardizedDeckEnvelope } from './api/deckLoader';
import { useDeckRouter } from './composables/useDeckRouter';
import { DECK_TITLE } from './deckTitle';
import RaPageMain from './pages/RaPageMain.vue';
import RaPageMilestoneDetail from './pages/RaPageMilestoneDetail.vue';
import RaPageMilestones from './pages/RaPageMilestones.vue';
import RaPageModuleFlow from './pages/RaPageModuleFlow.vue';
import RaPagePhaseDetail from './pages/RaPagePhaseDetail.vue';
import RaPageUmlGraph from './pages/RaPageUmlGraph.vue';
import { DECK_PAGES, type DeckPageId } from './types/deck';

const { nav, navigate } = useDeckRouter();
const envelope = ref<StandardizedDeckEnvelope | null>(null);
const loadError = ref('');

const PAGE_LABELS: Readonly<Record<DeckPageId, string>> = {
  main: '1. Main Phases',
  phase: '2. Phase Detail',
  milestones: '3. Milestones',
  milestone: '4. Milestone Detail',
  uml: '5. Classes and flowcharts',
  module: '6. Module Flow',
};

/** Load everything the pages show; also run again by "Try again". */
async function startDeck(): Promise<void> {
  loadError.value = '';
  try {
    envelope.value = await loadDeckEnvelope();
  } catch (err) {
    loadError.value = String(err);
  }
}

onMounted(startDeck);
</script>

<template>
  <div class="ra-app-root ra-deck-shell">
    <nav class="ra-deck-nav">
      <div class="ra-flex-row">
        <strong>{{ DECK_TITLE }}</strong>
      </div>
      <div class="ra-deck-tabs">
        <button
          v-for="page in DECK_PAGES"
          :key="page"
          type="button"
          class="ra-btn ra-btn--sm"
          :class="{ 'ra-btn--primary': nav.page === page }"
          :aria-current="nav.page === page ? 'page' : undefined"
          @click="navigate({ page })"
        >
          {{ PAGE_LABELS[page] }}
        </button>
      </div>
    </nav>

    <main class="ra-deck-content">
      <div v-if="loadError" class="ra-deck-card" role="alert">
        <strong>The documentation could not be loaded.</strong>
        <span class="ra-text-dim ra-mono">{{ loadError }}</span>
        <button type="button" class="ra-btn ra-btn--sm" @click="startDeck">Try again</button>
      </div>
      <div v-else-if="!envelope" class="ra-deck-card">Loading the documentation…</div>
      <template v-else>
        <RaPageMain
          v-if="nav.page === 'main'"
          :phases="envelope.phases"
          :metadata="envelope.metadata"
          @navigate="navigate"
        />
        <RaPagePhaseDetail
          v-else-if="nav.page === 'phase'"
          :phases="envelope.phases"
          :milestones="envelope.milestones"
          :selected-phase-id="nav.p"
          @navigate="navigate"
        />
        <RaPageMilestones
          v-else-if="nav.page === 'milestones'"
          :milestones="envelope.milestones"
          :phase-count="envelope.metadata.phase_count"
          @navigate="navigate"
        />
        <RaPageMilestoneDetail
          v-else-if="nav.page === 'milestone'"
          :milestones="envelope.milestones"
          :selected-id="nav.m"
          :tab="nav.tab"
          :task="nav.task"
          :classes="envelope.classes"
          :layer-order="envelope.layerOrder"
          @navigate="navigate"
        />
        <RaPageUmlGraph
          v-else-if="nav.page === 'uml'"
          :classes="envelope.classes"
          :edges="envelope.edges"
          :modules="envelope.modules"
          :columns="envelope.moduleColumns"
          :selected-class-id="nav.cls"
          :selected-fn-name="nav.fn"
          @navigate="navigate"
        />
        <RaPageModuleFlow
          v-else
          :columns="envelope.moduleColumns"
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
