<script setup lang="ts">
import { computed } from 'vue';
import type { PlanClass, PlanRelation, PlanRelationKind } from '../types/plan';
import RaPanZoomCanvas from './RaPanZoomCanvas.vue';
import { layoutPlanDiagram, LINE_H, PLAN_VIEW_MAX_H } from './planDiagramLayout';

const props = defineProps<{
  classes: PlanClass[];
  relations: PlanRelation[];
  layerOrder: string[];
  selected?: string;
  inCode: ReadonlySet<string>;
}>();

const emit = defineEmits<{
  (e: 'select', name: string): void;
}>();

const diagram = computed(() => layoutPlanDiagram(props.classes, props.relations, props.layerOrder));
const viewHeight = computed(() => Math.min(diagram.value.height, PLAN_VIEW_MAX_H));

/** Choose the clicked class, unless the click only ended a drag. */
function selectBox(name: string, wasDrag: boolean): void {
  if (!wasDrag) emit('select', name);
}

/** The arrow head of a relation; a composition has its mark at the start. */
function markerEnd(kind: PlanRelationKind): string | undefined {
  if (kind === 'inherits' || kind === 'implements') return 'url(#ra-plan-tri)';
  if (kind === 'uses') return 'url(#ra-plan-arrow)';
  return undefined;
}

/** True when the relation touches the chosen class. */
function isLinked(src: string, dst: string): boolean {
  return props.selected !== undefined && (props.selected === src || props.selected === dst);
}
</script>

<template>
  <RaPanZoomCanvas
    v-slot="{ wasDrag }"
    class="ra-plan-diagram"
    label="Class diagram of the plan"
    :content="{ x: 0, y: 0, width: diagram.width, height: diagram.height }"
    :height="viewHeight"
    :reset-key="diagram.boxes.map((box) => box.cls.name).join()"
    wheel-needs-ctrl
  >
      <defs>
        <marker id="ra-plan-tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto">
          <path d="M1,1 L11,6 L1,11 Z" class="ra-plan-marker-hollow" />
        </marker>
        <marker id="ra-plan-arrow" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto">
          <path d="M1,1 L11,6 L1,11" class="ra-plan-marker-open" />
        </marker>
        <marker id="ra-plan-diamond" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="14" markerHeight="10" orient="auto">
          <path d="M1,5 L8,1 L15,5 L8,9 Z" class="ra-plan-marker-solid" />
        </marker>
      </defs>
      <text v-for="col in diagram.columns" :key="col.layer" :x="col.x" y="22" class="ra-plan-col__label">{{ col.layer }}</text>
      <g v-for="(edge, i) in diagram.edges" :key="i" :class="['ra-plan-edge', `is-${edge.kind}`, { 'is-active': isLinked(edge.rel.src, edge.rel.dst) }]">
        <path :d="edge.d" :marker-end="markerEnd(edge.kind)" :marker-start="edge.kind === 'composes' ? 'url(#ra-plan-diamond)' : undefined" />
        <text v-if="edge.rel.label" :x="edge.labelX" :y="edge.labelY" class="ra-plan-edge__label">{{ edge.rel.label }}</text>
      </g>
      <g
        v-for="box in diagram.boxes"
        :key="box.cls.name"
        :class="['ra-plan-box', `is-${box.cls.change}`, { 'is-selected': selected === box.cls.name }]"
        role="button"
        tabindex="0"
        :aria-label="`Show ${box.cls.name}`"
        :aria-pressed="selected === box.cls.name"
        @click="selectBox(box.cls.name, wasDrag())"
        @keydown.enter="emit('select', box.cls.name)"
        @keydown.space.prevent="emit('select', box.cls.name)"
      >
        <rect :x="box.x" :y="box.y" :width="box.width" :height="box.height" rx="6" />
        <text :x="box.x + 10" :y="box.y + 17" class="ra-plan-box__name">{{ box.cls.name }}</text>
        <text :x="box.x + 10" :y="box.y + 32" class="ra-plan-box__meta">
          «{{ box.cls.stereotype }}» · {{ box.cls.change }}{{ inCode.has(box.cls.name) ? ' · ✓ in code' : '' }}
        </text>
        <text v-for="(line, lineIndex) in box.lines" :key="lineIndex" :x="box.x + 10" :y="box.y + 52 + lineIndex * LINE_H" class="ra-plan-box__line">{{ line }}</text>
      </g>
  </RaPanZoomCanvas>
</template>
