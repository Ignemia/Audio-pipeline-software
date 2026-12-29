<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue';
import RaModuleNodeBox from '../components/RaModuleNodeBox.vue';
import RaPanZoomCanvas from '../components/RaPanZoomCanvas.vue';
import {
  buildModuleCanvasLayout,
  FOCUS_MARGIN_X,
  FOCUS_MARGIN_Y,
  FOCUS_MAX_ZOOM,
  FOCUS_PAD,
  isHiddenModule,
  isModuleName,
  MAP_COLOUR_LEGEND,
  type ModuleBox,
} from '../components/moduleCanvasLayout';
import type { DecodedClass, DecodedEdge, DeckPageId, ModuleEntry } from '../types/deck';

const props = defineProps<{
  columns: string[];
  modules: ModuleEntry[];
  classes: DecodedClass[];
  edges: DecodedEdge[];
  selectedMod?: string;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; mod?: string; cls?: string }): void;
}>();

const canvas = ref<InstanceType<typeof RaPanZoomCanvas> | null>(null);
const expanded = ref<Set<string>>(new Set());
const hovered = ref<string | null>(null);
const search = ref('');
const missedSearch = ref('');

const visibleModules = computed(() => props.modules.filter((mod) => !isHiddenModule(mod)));
const layout = computed(() =>
  buildModuleCanvasLayout(props.columns, props.modules, props.classes, props.edges, expanded.value)
);

const hotSet = computed(() => {
  const name = hovered.value;
  if (!name) return null;
  const hot = new Set<string>([name]);
  for (const link of layout.value.links) {
    if (link.from === name) hot.add(link.to);
    if (link.to === name) hot.add(link.from);
  }
  return hot;
});

/** While a module is hovered, its neighbours stand out and the rest fades. */
function toneOf(box: ModuleBox): 'normal' | 'hot' | 'dim' {
  if (!hotSet.value) return 'normal';
  return hotSet.value.has(box.mod.module) ? 'hot' : 'dim';
}

/** The class of a link: out of, into or unrelated to the hovered module. */
function linkTone(from: string, to: string): string {
  if (!hovered.value) return '';
  if (from === hovered.value) return 'is-out';
  if (to === hovered.value) return 'is-in';
  return 'is-dim';
}

/** Bring the whole map into view. */
function fitAll(): void {
  canvas.value?.fitTo(layout.value.bounds);
}

/** True when the click that is being handled ended a drag of the canvas. */
function wasDrag(): boolean {
  return canvas.value?.wasDrag() ?? false;
}

/** Open a module and move the view to it. */
async function focusModule(name: string): Promise<void> {
  if (!visibleModules.value.some((mod) => mod.module === name)) return;
  expanded.value = new Set([...expanded.value, name]);
  await nextTick();
  const box = layout.value.boxes.find((entry) => entry.mod.module === name);
  if (!box) return;
  const origin = { x: box.x - FOCUS_MARGIN_X, y: box.y - FOCUS_MARGIN_Y };
  const size = { width: box.width + FOCUS_MARGIN_X * 2, height: box.height + FOCUS_MARGIN_Y * 2 };
  canvas.value?.fitTo({ ...origin, ...size }, FOCUS_PAD, FOCUS_MAX_ZOOM);
}

/** Open or close a module, unless the click only ended a drag. */
function toggle(name: string): void {
  if (wasDrag()) return;
  const next = new Set(expanded.value);
  if (next.has(name)) next.delete(name);
  else next.add(name);
  expanded.value = next;
}

/** Go to the page of a class, unless the click only ended a drag. */
function openClass(classId: string): void {
  if (wasDrag()) return;
  emit('navigate', { page: 'uml', cls: classId });
}

/** Open or close every module and show the whole map. */
function setAllExpanded(open: boolean): void {
  expanded.value = open ? new Set(visibleModules.value.map((mod) => mod.module)) : new Set();
  void nextTick(fitAll);
}

/** A choice from the list searches at once; typed text waits for Enter. */
function onSearchInput(): void {
  if (isModuleName(visibleModules.value, search.value)) onSearch();
}

/** Go to the module whose name is, or else holds, the searched text. */
function onSearch(): void {
  const query = search.value.trim().toLowerCase();
  missedSearch.value = '';
  if (!query) return;
  const hit =
    visibleModules.value.find((mod) => mod.module.toLowerCase() === query) ??
    visibleModules.value.find((mod) => mod.module.toLowerCase().includes(query));
  if (!hit) {
    missedSearch.value = search.value.trim();
    return;
  }
  // the same module again changes no address, so the view is moved here
  if (hit.module === props.selectedMod) void focusModule(hit.module);
  else emit('navigate', { page: 'module', mod: hit.module });
}

const unknownMod = computed(
  () =>
    Boolean(props.selectedMod) && !visibleModules.value.some((mod) => mod.module === props.selectedMod)
);

watch(
  () => props.selectedMod,
  (name) => {
    if (name) void focusModule(name);
  }
);

onMounted(async () => {
  await nextTick();
  // without a named module the map stays at full size, where its names can be read
  if (props.selectedMod && !unknownMod.value) await focusModule(props.selectedMod);
});
</script>

<template>
  <section class="ra-modcanvas">
    <div class="ra-modcanvas__toolbar">
      <h2 class="ra-heading">Module Flow</h2>
      <span class="ra-text-dim">{{ visibleModules.length }} modules · drag to pan · scroll to zoom · Fit shows all · click a module to see its classes</span>
      <span class="ra-modcanvas__spacer" />
      <input
        v-model="search"
        class="ra-modcanvas__search"
        list="ra-modcanvas-modules"
        placeholder="Find module…"
        aria-label="Find module"
        @keydown.enter="onSearch"
        @input="onSearchInput"
      />
      <datalist id="ra-modcanvas-modules">
        <option v-for="entry in visibleModules" :key="entry.module" :value="entry.module" />
      </datalist>
      <button type="button" class="ra-btn ra-btn--sm" @click="setAllExpanded(true)">Expand all</button>
      <button type="button" class="ra-btn ra-btn--sm" @click="setAllExpanded(false)">Collapse all</button>
    </div>
    <div v-if="unknownMod" class="ra-modcanvas__legend">There is no module "{{ selectedMod }}".</div>
    <div v-if="missedSearch" class="ra-modcanvas__legend" role="status">No module found for "{{ missedSearch }}".</div>

    <RaPanZoomCanvas ref="canvas" class="ra-panzoom--fill" svg-class="ra-modcanvas__svg" label="Module map" :content="layout.bounds">
      <template #defs>
        <defs>
          <marker id="ra-mc-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" class="ra-modcanvas__arrow" />
          </marker>
          <marker id="ra-mc-arrow-uses" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" class="ra-modcanvas__arrow-uses" />
          </marker>
          <marker id="ra-mc-arrow-inherit" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" class="ra-modcanvas__arrow-inherit" />
          </marker>
        </defs>
      </template>
      <g v-if="layout.group">
        <rect
          :x="layout.group.x"
          :y="layout.group.y"
          :width="layout.group.width"
          :height="layout.group.height"
          rx="14"
          class="ra-modcanvas__group"
        />
      </g>
      <text v-for="label in layout.labels" :key="label.label" :x="label.x" :y="label.y" class="ra-modcanvas__col-label">
        {{ label.label }}
      </text>
      <path
        v-for="link in layout.links"
        :key="link.key"
        :d="link.d"
        class="ra-modcanvas__link"
        :class="linkTone(link.from, link.to)"
        marker-end="url(#ra-mc-arrow)"
      />
      <RaModuleNodeBox
        v-for="box in layout.boxes"
        :key="box.mod.module"
        :box="box"
        :tone="toneOf(box)"
        :selected="box.mod.module === selectedMod"
        @toggle="toggle"
        @hover="hovered = $event"
        @open-class="openClass"
      />
    </RaPanZoomCanvas>
    <div class="ra-modcanvas__legend ra-text-dim">
      Arrows point to what is used · {{ MAP_COLOUR_LEGEND }} · point at a module · click a class to see its flowcharts
    </div>
  </section>
</template>
