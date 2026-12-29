<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import type { DecodedClass, DecodedEdge } from '../types/deck';
import RaPanZoomCanvas from './RaPanZoomCanvas.vue';
import { truncate } from './svgGeometry';
import { layoutUmlNeighbours, UML_BOX_H, UML_BOX_W, UML_VIEW_W } from './umlNeighbourLayout';

const props = defineProps<{
  cls: DecodedClass;
  classes: DecodedClass[];
  edges: DecodedEdge[];
}>();

const emit = defineEmits<{
  (e: 'open', cls: DecodedClass): void;
}>();

const BOX_TEXT_X = 10;
const BOX_NAME_Y = 18;
const BOX_META_Y = 34;
const BOX_NAME_CHARS = 22;
const HEAD_Y = 16;
const ARROW_KINDS = ['inherits', 'uses'] as const;

const showAll = ref(false);
watch(
  () => props.cls.id,
  () => (showAll.value = false)
);

const picture = computed(() => layoutUmlNeighbours(props.cls, props.classes, props.edges, showAll.value));

/** Show another class of the picture, unless the click only ended a drag. */
function openNeighbour(cls: DecodedClass, wasDrag: boolean): void {
  if (!wasDrag) emit('open', cls);
}
</script>

<template>
  <div v-if="picture.total > picture.shown || showAll" class="ra-flex-row">
    <span class="ra-text-dim">{{ picture.shown }} of {{ picture.total }} related classes are drawn</span>
    <button type="button" class="ra-btn ra-btn--sm" @click="showAll = !showAll">
      {{ showAll ? 'Show fewer' : 'Show all' }}
    </button>
  </div>
  <RaPanZoomCanvas
    v-slot="{ wasDrag }"
    svg-class="ra-framed-svg"
    :label="`Classes related to ${cls.name}`"
    :content="{ x: 0, y: 0, width: UML_VIEW_W, height: picture.height }"
    :height="picture.viewHeight"
    :reset-key="`${cls.id}:${showAll}`"
    :start-fitted="!showAll"
    wheel-needs-ctrl
  >
    <defs>
      <marker
        v-for="kind in ARROW_KINDS"
        :id="`ra-uml-arrow-${kind}`"
        :key="kind"
        viewBox="0 0 10 10"
        refX="9"
        refY="5"
        markerWidth="6"
        markerHeight="6"
        orient="auto"
      >
        <path d="M 0 0 L 10 5 L 0 10 z" class="ra-uml-arrow" :class="`is-${kind}`" />
      </marker>
    </defs>
    <text v-for="head in picture.heads" :key="head.label" :x="head.x" :y="HEAD_Y" class="ra-uml-box__meta">
      {{ head.label }}
    </text>
    <line
      v-for="(link, i) in picture.links"
      :key="i"
      :x1="link.x1"
      :y1="link.y1"
      :x2="link.x2"
      :y2="link.y2"
      class="ra-uml-link"
      :class="`is-${link.kind}`"
      :marker-end="`url(#ra-uml-arrow-${link.kind})`"
    >
      <title>{{ link.title }}</title>
    </line>
    <g
      v-for="node in picture.nodes"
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
      <title>{{ node.cls.name }}{{ node.cls.doc ? `: ${node.cls.doc}` : '' }}</title>
      <rect :x="node.x" :y="node.y" :width="UML_BOX_W" :height="UML_BOX_H" rx="7" />
      <text :x="node.x + BOX_TEXT_X" :y="node.y + BOX_NAME_Y" class="ra-uml-box__name">
        {{ truncate(node.cls.name, BOX_NAME_CHARS) }}
      </text>
      <text :x="node.x + BOX_TEXT_X" :y="node.y + BOX_META_Y" class="ra-uml-box__meta">{{ node.cls.methods.length }} methods</text>
    </g>
  </RaPanZoomCanvas>
  <div class="ra-legend">
    <span class="ra-legend__item is-inherits">builds on (inherits)</span>
    <span class="ra-legend__item is-uses">uses (dashed)</span>
    <span>an arrow points to the class that is used or built on</span>
  </div>
</template>
