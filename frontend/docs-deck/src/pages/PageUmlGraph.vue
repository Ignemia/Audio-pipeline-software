<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { uniq } from 'lodash-es';
import { RaPillBadge } from '@shared/index';
import { loadClassCfgLazy } from '../api/deckLoader';
import CfgFlowchartSvg from '../components/CfgFlowchartSvg.vue';
import { truncate } from '../components/svgGeometry';
import type { ClassCfgBundle, DecodedClass, DecodedEdge, DeckPageId } from '../types/deck';

const props = defineProps<{
  classes: DecodedClass[];
  edges: DecodedEdge[];
  selectedClassId?: number;
  selectedFnName?: string;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; cls?: number; fn?: string; mod?: string }): void;
}>();

const search = ref('');
const moduleFilter = ref('all');
const cfgBundle = ref<ClassCfgBundle | null>(null);
const cfgLoading = ref(false);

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

const activeMethodName = computed(() => {
  if (props.selectedFnName && cfgBundle.value?.methods[props.selectedFnName]) return props.selectedFnName;
  const first = activeClass.value?.methods[0]?.name;
  return first ?? '';
});

const relatedEdges = computed(() => {
  if (!activeClass.value) return [];
  const cid = activeClass.value.id;
  return props.edges.filter((e) => e.srcId === cid || e.dstId === cid).slice(0, 14);
});

const umlCoords = computed(() => {
  if (!activeClass.value) return { nodes: [] as Array<{ cls: DecodedClass; x: number; y: number; center: boolean }>, links: [] as Array<{ x1: number; y1: number; x2: number; y2: number; kind: string }> };
  const centerCls = activeClass.value;
  const neighbors = uniq(relatedEdges.value.map((e) => (e.srcId === centerCls.id ? e.dstId : e.srcId)))
    .map((id) => props.classes.find((c) => c.id === id))
    .filter((c): c is DecodedClass => Boolean(c));
  const nodes: Array<{ cls: DecodedClass; x: number; y: number; center: boolean }> = [{ cls: centerCls, x: 310, y: 185, center: true }];
  neighbors.forEach((nb, i) => {
    const angle = (i / Math.max(1, neighbors.length)) * Math.PI * 2;
    nodes.push({ cls: nb, x: 310 + Math.cos(angle) * 240, y: 185 + Math.sin(angle) * 145, center: false });
  });
  const byId = new Map(nodes.map((n) => [n.cls.id, n]));
  const links = relatedEdges.value
    .map((e) => {
      const a = byId.get(e.srcId);
      const b = byId.get(e.dstId);
      if (!a || !b) return null;
      return { x1: a.x + 85, y1: a.y + 22, x2: b.x + 85, y2: b.y + 22, kind: e.kind };
    })
    .filter((l): l is { x1: number; y1: number; x2: number; y2: number; kind: string } => Boolean(l));
  return { nodes, links };
});

async function refreshCfg(clsId: number): Promise<void> {
  cfgLoading.value = true;
  try {
    cfgBundle.value = await loadClassCfgLazy(clsId);
  } finally {
    cfgLoading.value = false;
  }
}

watch(
  () => activeClass.value?.id,
  (id) => {
    if (id !== undefined) void refreshCfg(id);
  },
  { immediate: true }
);
</script>

<template>
  <div class="ra-uml-split">
    <aside class="ra-uml-sidebar">
      <strong>Classes ({{ filteredClasses.length }} / {{ classes.length }})</strong>
      <input v-model="search" class="ra-field-input" placeholder="Filter class or module..." />
      <select v-model="moduleFilter" class="ra-field-input">
        <option value="all">All Modules ({{ allModules.length }})</option>
        <option v-for="m in allModules" :key="m" :value="m">{{ m }}</option>
      </select>

      <div
        v-for="cls in filteredClasses"
        :key="cls.id"
        class="ra-uml-list-item"
        :class="{ 'is-selected': activeClass?.id === cls.id }"
        @click="emit('navigate', { page: 'uml', cls: cls.id, fn: cls.methods[0]?.name })"
      >
        <strong>{{ cls.name }}</strong>
        <span class="ra-text-dim ra-mono">{{ cls.module }}</span>
      </div>
    </aside>

    <section v-if="activeClass" class="ra-uml-canvas-wrap">
      <div class="ra-flex-row" style="justify-content: space-between; flex-wrap: wrap">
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

      <svg class="ra-uml-svg" viewBox="0 0 800 420">
        <line
          v-for="(lk, i) in umlCoords.links"
          :key="i"
          :x1="lk.x1"
          :y1="lk.y1"
          :x2="lk.x2"
          :y2="lk.y2"
          :stroke="lk.kind === 'inherits' ? '#2dce89' : '#5e72e4'"
          stroke-width="1.6"
          :stroke-dasharray="lk.kind === 'uses' ? '5 4' : undefined"
        />
        <g
          v-for="node in umlCoords.nodes"
          :key="node.cls.id"
          style="cursor: pointer"
          @click="emit('navigate', { page: 'uml', cls: node.cls.id, fn: node.cls.methods[0]?.name })"
        >
          <rect
            :x="node.x"
            :y="node.y"
            width="170"
            height="44"
            rx="7"
            :fill="node.center ? '#1f2533' : '#12151d'"
            :stroke="node.center ? '#38bdf8' : '#262c3b'"
            stroke-width="2"
          />
          <text :x="node.x + 10" :y="node.y + 18" fill="#e2e8f0" font-size="11" font-weight="700">{{ truncate(node.cls.name, 22) }}</text>
          <text :x="node.x + 10" :y="node.y + 34" fill="#8a96a8" font-size="9" font-family="monospace">{{ node.cls.methods.length }} methods</text>
        </g>
      </svg>

      <div>
        <strong>Methods — Click Any Function to Render Live AST Control-Flow Graph</strong>
        <div class="ra-flex-row" style="flex-wrap: wrap; margin-top: 8px">
          <button
            v-for="m in activeClass.methods"
            :key="m.name"
            type="button"
            class="ra-method-chip"
            :class="{ 'is-active': activeMethodName === m.name }"
            @click="emit('navigate', { page: 'uml', cls: activeClass.id, fn: m.name })"
          >
            {{ m.name }}{{ m.signature }}
          </button>
        </div>
      </div>

      <div v-if="cfgLoading" class="ra-text-dim">Loading CFG chunk...</div>
      <CfgFlowchartSvg
        v-else-if="cfgBundle && activeMethodName && cfgBundle.methods[activeMethodName]"
        :cfg="cfgBundle.methods[activeMethodName]"
      />
    </section>
  </div>
</template>
