<script setup lang="ts">
import { computed, ref } from 'vue';
import { uniq } from 'lodash-es';
import { RaPillBadge } from '@shared/index';
import CfgFlowchartSvg from '../components/CfgFlowchartSvg.vue';
import PanZoomCanvas from '../components/PanZoomCanvas.vue';
import { truncate } from '../components/svgGeometry';
import {
  layoutUmlNeighbours,
  UML_BOX_H,
  UML_BOX_W,
  UML_VIEW_H,
  UML_VIEW_W,
} from '../components/umlNeighbourLayout';
import { useClassCfg } from '../composables/useClassCfg';
import { encodeNavHash } from '../composables/useDeckRouter';
import type { DecodedClass, DecodedEdge, DeckPageId } from '../types/deck';

const props = defineProps<{
  classes: DecodedClass[];
  edges: DecodedEdge[];
  selectedClassId?: number;
  selectedFnName?: string;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; cls?: number; fn?: string; mod?: string }): void;
}>();

const BOX_TEXT_X = 10;
const BOX_NAME_Y = 18;
const BOX_META_Y = 34;
const BOX_NAME_CHARS = 22;

const search = ref('');
const moduleFilter = ref('all');

const allModules = computed(() => uniq(props.classes.map((c) => c.module)).sort());

const filteredClasses = computed(() => {
  const q = search.value.trim().toLowerCase();
  return props.classes.filter((c) => {
    if (moduleFilter.value !== 'all' && c.module !== moduleFilter.value) return false;
    if (!q) return true;
    return c.name.toLowerCase().includes(q) || c.module.toLowerCase().includes(q);
  });
});

const activeClass = computed(
  () => props.classes.find((c) => c.id === props.selectedClassId) ?? filteredClasses.value[0] ?? null
);

const { cfgBundle, cfgLoading, cfgError } = useClassCfg(() => activeClass.value?.id);

const activeMethodName = computed(() => {
  if (props.selectedFnName && cfgBundle.value?.methods[props.selectedFnName]) return props.selectedFnName;
  const first = activeClass.value?.methods[0]?.name;
  return first ?? '';
});

const umlCoords = computed(() => layoutUmlNeighbours(activeClass.value, props.classes, props.edges));
const UML_CONTENT = { x: 0, y: 0, w: UML_VIEW_W, h: UML_VIEW_H };

/** What the list is narrowed to, as the empty list names it. */
const filterText = computed(() => {
  const parts = [search.value.trim(), moduleFilter.value === 'all' ? '' : moduleFilter.value];
  return parts.filter(Boolean).map((part) => `"${part}"`).join(' in ');
});

/** The address of a class page: its first function is the one shown. */
function classTarget(cls: DecodedClass): { page: DeckPageId; cls: number; fn?: string } {
  return { page: 'uml', cls: cls.id, fn: cls.methods[0]?.name };
}

/** Show another class of the picture, unless the click only ended a drag. */
function openNeighbour(cls: DecodedClass, wasDrag: boolean): void {
  if (!wasDrag) emit('navigate', classTarget(cls));
}
</script>

<template>
  <div class="ra-uml-split">
    <aside class="ra-uml-sidebar">
      <strong>Classes ({{ filteredClasses.length }} / {{ classes.length }})</strong>
      <input v-model="search" class="ra-field-input" placeholder="Filter class or module..." aria-label="Filter class or module" />
      <select v-model="moduleFilter" class="ra-field-input" aria-label="Module">
        <option value="all">All Modules ({{ allModules.length }})</option>
        <option v-for="m in allModules" :key="m" :value="m">{{ m }}</option>
      </select>

      <p v-if="filteredClasses.length === 0">No class found for {{ filterText }}.</p>
      <a
        v-for="cls in filteredClasses"
        :key="cls.id"
        class="ra-uml-list__item"
        :class="{ 'is-selected': activeClass?.id === cls.id }"
        :aria-current="activeClass?.id === cls.id ? 'true' : undefined"
        :href="encodeNavHash(classTarget(cls))"
        @click.exact.prevent="emit('navigate', classTarget(cls))"
      >
        <strong>{{ cls.name }}</strong>
        <span class="ra-text-dim ra-mono">{{ cls.module }}</span>
      </a>
    </aside>

    <section v-if="activeClass" class="ra-uml-canvas-wrap">
      <div class="ra-flex-row ra-flex-row--between ra-flex-row--wrap">
        <div>
          <h3>{{ activeClass.name }}</h3>
          <span class="ra-text-dim ra-mono">{{ activeClass.file }}:{{ activeClass.line }} · {{ activeClass.doc }}</span>
        </div>
        <div class="ra-flex-row">
          <RaPillBadge :label="activeClass.module" tone="accent" />
          <button type="button" class="ra-btn ra-btn--sm" @click="emit('navigate', { page: 'module', mod: activeClass.module })">
            View Module Flow
          </button>
        </div>
      </div>

      <PanZoomCanvas
        v-slot="{ wasDrag }"
        svg-class="ra-uml-svg"
        :label="`Classes related to ${activeClass.name}`"
        :content="UML_CONTENT"
        :reset-key="activeClass.id"
        wheel-needs-ctrl
        start-fitted
      >
        <line
          v-for="(lk, i) in umlCoords.links"
          :key="i"
          :x1="lk.x1"
          :y1="lk.y1"
          :x2="lk.x2"
          :y2="lk.y2"
          class="ra-uml-link"
          :class="`is-${lk.kind}`"
        />
        <g
          v-for="node in umlCoords.nodes"
          :key="node.cls.id"
          class="ra-uml-box"
          :class="{ 'is-center': node.center }"
          role="button"
          tabindex="0"
          :aria-label="`Open class ${node.cls.name}`"
          @click="openNeighbour(node.cls, wasDrag())"
          @keydown.enter="openNeighbour(node.cls, false)"
          @keydown.space.prevent="openNeighbour(node.cls, false)"
        >
          <rect
            :x="node.x"
            :y="node.y"
            :width="UML_BOX_W"
            :height="UML_BOX_H"
            rx="7"
          />
          <text :x="node.x + BOX_TEXT_X" :y="node.y + BOX_NAME_Y" class="ra-uml-box__name">
            {{ truncate(node.cls.name, BOX_NAME_CHARS) }}
          </text>
          <text :x="node.x + BOX_TEXT_X" :y="node.y + BOX_META_Y" class="ra-uml-box__meta">{{ node.cls.methods.length }} methods</text>
        </g>
      </PanZoomCanvas>
      <div class="ra-legend">
        <span class="ra-legend__item is-inherits">builds on (inherits)</span>
        <span class="ra-legend__item is-uses">uses (dashed)</span>
      </div>

      <div>
        <strong v-if="activeClass.methods.length > 0">Functions — click one to see its flowchart</strong>
        <p v-else class="ra-text-dim">This class has no functions.</p>
        <div class="ra-flex-row ra-flex-row--wrap ra-flex-row--below">
          <button
            v-for="m in activeClass.methods"
            :key="m.name"
            type="button"
            class="ra-method-chip"
            :class="{ 'is-active': activeMethodName === m.name }"
            @click="emit('navigate', { page: 'uml', cls: activeClass.id, fn: m.name })"
          >
            {{ m.name }}{{ m.signature }}
            <span v-if="m.doc" class="ra-method-chip__doc">{{ m.doc }}</span>
          </button>
        </div>
      </div>

      <div v-if="cfgLoading" class="ra-text-dim">Loading the flowchart…</div>
      <div v-else-if="cfgError" class="ra-deck-card">The flowchart could not be loaded: {{ cfgError }}</div>
      <CfgFlowchartSvg
        v-else-if="cfgBundle && activeMethodName && cfgBundle.methods[activeMethodName]"
        :cfg="cfgBundle.methods[activeMethodName]"
      />
    </section>
    <section v-else class="ra-uml-canvas-wrap">
      <p>No class found for {{ filterText }}.</p>
    </section>
  </div>
</template>
