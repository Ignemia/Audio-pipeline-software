<script setup lang="ts">
import { computed, ref } from 'vue';
import { uniq } from 'lodash-es';
import { RaPillBadge } from '@shared/index';
import { askedOrFirst } from '../components/askedEntry';
import RaAppClassGraph from '../components/RaAppClassGraph.vue';
import RaCfgFlowchartSvg from '../components/RaCfgFlowchartSvg.vue';
import { groupByLayer, matchesClass } from '../components/classList';
import RaUmlNeighbourGraph from '../components/RaUmlNeighbourGraph.vue';
import { useClassCfg } from '../composables/useClassCfg';
import { encodeNavHash } from '../composables/useDeckRouter';
import type { DecodedClass, DecodedEdge, DeckPageId, ModuleEntry } from '../types/deck';

const props = defineProps<{
  classes: DecodedClass[];
  edges: DecodedEdge[];
  modules: ModuleEntry[];
  columns: string[];
  selectedClassId?: string;
  selectedFnName?: string;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; cls?: string; fn?: string; mod?: string }): void;
}>();

const search = ref('');
const moduleFilter = ref('all');

const allModules = computed(() => uniq(props.classes.map((cls) => cls.module)).sort());

const filteredClasses = computed(() =>
  props.classes.filter(
    (cls) =>
      (moduleFilter.value === 'all' || cls.module === moduleFilter.value) && matchesClass(cls, search.value)
  )
);
const classGroups = computed(() => groupByLayer(filteredClasses.value, props.modules));

/** The class of the address; without one the page shows the whole application. */
const activeClass = computed(
  () => props.classes.find((cls) => cls.id === props.selectedClassId) ?? null
);

const { cfgBundle, cfgLoading, cfgError, refreshCfg } = useClassCfg(() => activeClass.value?.id);

/** Taken from the class, so that it is right while the flowcharts load; empty for an unknown one. */
const activeMethodName = computed(
  () => askedOrFirst(activeClass.value?.methods ?? [], (method) => method.name, props.selectedFnName)?.name ?? ''
);

/** What the list is narrowed to, as the empty list names it. */
const filterText = computed(() => {
  const parts = [search.value.trim(), moduleFilter.value === 'all' ? '' : moduleFilter.value];
  return parts.filter(Boolean).map((part) => `"${part}"`).join(' in ');
});

/** The address of a class page: its first function is the one shown. */
function classTarget(cls: DecodedClass): { page: DeckPageId; cls: string; fn?: string } {
  return { page: 'uml', cls: cls.id, fn: cls.methods[0]?.name };
}

/** Show a class that was clicked in the graph of the whole application. */
function openClass(classId: string): void {
  const cls = props.classes.find((entry) => entry.id === classId);
  if (cls) emit('navigate', classTarget(cls));
}

/** Leave the class and show the whole application. */
function showApplication(): void {
  emit('navigate', { page: 'uml', cls: undefined, fn: undefined });
}
</script>

<template>
  <div class="ra-uml-split">
    <aside class="ra-uml-sidebar">
      <h2 class="ra-heading">Classes and functions ({{ filteredClasses.length }} / {{ classes.length }})</h2>
      <input v-model="search" class="ra-field-input" placeholder="Filter name, task or function..." aria-label="Filter by name, description or function" />
      <select v-model="moduleFilter" class="ra-field-input" aria-label="Module">
        <option value="all">All Modules ({{ allModules.length }})</option>
        <option v-for="moduleName in allModules" :key="moduleName" :value="moduleName">{{ moduleName }}</option>
      </select>

      <p v-if="filteredClasses.length === 0">No class found for {{ filterText }}.</p>
      <template v-for="group in classGroups" :key="group.layer">
        <h3 class="ra-uml-list__group">{{ group.layer }}</h3>
        <a
          v-for="cls in group.classes"
          :key="cls.id"
          class="ra-uml-list__item"
          :class="{ 'is-selected': activeClass?.id === cls.id }"
          :aria-current="activeClass?.id === cls.id ? 'true' : undefined"
          :href="encodeNavHash(classTarget(cls))"
          @click.exact.prevent="emit('navigate', classTarget(cls))"
        >
          <strong>{{ cls.name }}</strong>
          <span v-if="cls.doc">{{ cls.doc }}</span>
          <span class="ra-text-dim ra-mono">{{ cls.module }}</span>
        </a>
      </template>
    </aside>

    <!-- kept while a class is shown, so that the way back finds the same place and open modules -->
    <KeepAlive>
      <RaAppClassGraph
        v-if="!selectedClassId"
        :columns="columns"
        :modules="modules"
        :classes="classes"
        :edges="edges"
        @open-class="openClass"
      />
    </KeepAlive>

    <section v-if="activeClass" class="ra-uml-canvas-wrap">
      <div class="ra-flex-row ra-flex-row--between ra-flex-row--wrap">
        <div>
          <h3>{{ activeClass.name }}</h3>
          <p v-if="activeClass.doc">{{ activeClass.doc }}</p>
          <span class="ra-text-dim ra-mono">{{ activeClass.file }}:{{ activeClass.line }}</span>
        </div>
        <div class="ra-flex-row">
          <RaPillBadge :label="activeClass.module" tone="accent" />
          <button type="button" class="ra-btn ra-btn--sm" @click="showApplication">Whole application</button>
          <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'module', mod: activeClass.module })">
            View Module Flow
          </button>
        </div>
      </div>

      <RaUmlNeighbourGraph
        :cls="activeClass"
        :classes="classes"
        :edges="edges"
        @open="emit('navigate', classTarget($event))"
      />

      <div>
        <h4 v-if="activeClass.methods.length > 0" class="ra-heading">Functions — click one to see its flowchart</h4>
        <p v-else class="ra-text-dim">This class has no functions.</p>
        <div class="ra-flex-row ra-flex-row--wrap ra-flex-row--below">
          <button
            v-for="method in activeClass.methods"
            :key="method.name"
            type="button"
            class="ra-method-chip"
            :class="{ 'is-active': activeMethodName === method.name }"
            :aria-current="activeMethodName === method.name ? 'true' : undefined"
            @click="emit('navigate', { page: 'uml', cls: activeClass.id, fn: method.name })"
          >
            {{ method.name }}{{ method.signature }}
            <span v-if="method.doc" class="ra-method-chip__doc">{{ method.doc }}</span>
          </button>
        </div>
      </div>

      <p v-if="selectedFnName && !activeMethodName" role="alert">
        There is no function "{{ selectedFnName }}" in this class any more.
      </p>

      <div v-if="cfgLoading" class="ra-text-dim">Loading the flowchart…</div>
      <div v-else-if="cfgError" class="ra-deck-card" role="alert">
        <span>The flowchart could not be loaded: {{ cfgError }}</span>
        <button type="button" class="ra-btn ra-btn--sm" @click="refreshCfg(activeClass.id)">Try again</button>
      </div>
      <RaCfgFlowchartSvg
        v-else-if="cfgBundle && activeMethodName && cfgBundle.methods[activeMethodName]"
        :cfg="cfgBundle.methods[activeMethodName]"
      />
    </section>
    <section v-else-if="selectedClassId" class="ra-uml-canvas-wrap">
      <p role="alert">There is no class "{{ selectedClassId }}" any more. Choose one from the list.</p>
      <div>
        <button type="button" class="ra-btn ra-btn--sm" @click="showApplication">Whole application</button>
      </div>
    </section>
  </div>
</template>
