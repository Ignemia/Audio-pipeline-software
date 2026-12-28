<script setup lang="ts">
import { computed } from 'vue';
import type { CfgMethodDoc } from '../types/deck';
import { CFG_LABEL_CHARS, CFG_NODE_H, CFG_NODE_W, CFG_VIEW_H, layoutCfg } from './cfgLayout';
import PanZoomCanvas from './PanZoomCanvas.vue';
import { truncate } from './svgGeometry';

const props = defineProps<{
  cfg: CfgMethodDoc;
}>();

/** What each kind of step is called, in the order of the legend. */
const KIND_WORDS: Record<string, string> = {
  entry: 'Start',
  stmt: 'Step',
  branch: 'Check',
  loop: 'Repeat',
  try: 'Try',
  except: 'On error',
  finally: 'Always at the end',
  return: 'Return',
  raise: 'Raise error',
  exit: 'End',
};
const TEXT_X = 8;
const KIND_Y = 13;
const LABEL_Y = 26;

const layout = computed(() => layoutCfg(props.cfg));
</script>

<template>
  <div class="ra-legend">
    <span v-for="(word, kind) in KIND_WORDS" :key="kind" class="ra-legend__item ra-cfg-node" :class="`is-${kind}`">
      {{ word }}
    </span>
    <span class="ra-text-dim">An arrow shows what runs next; its word says when.</span>
  </div>
  <PanZoomCanvas
    svg-class="ra-cfg-svg"
    :label="`Flowchart of ${cfg.fn}`"
    :content="{ x: 0, y: 0, w: layout.width, h: layout.height }"
    :height="CFG_VIEW_H"
    :reset-key="cfg.fn + cfg.start_line"
    wheel-needs-ctrl
  >
    <template #defs>
    <defs>
      <marker id="ra-cfg-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
        <polygon points="0 0, 8 3, 0 6" class="ra-cfg-arrow" />
      </marker>
    </defs>
    </template>

    <g v-for="(arrow, idx) in layout.arrows" :key="idx">
      <line
        :x1="arrow.x1"
        :y1="arrow.y1"
        :x2="arrow.x2"
        :y2="arrow.y2"
        class="ra-cfg-edge"
        marker-end="url(#ra-cfg-arrow)"
      />
      <text :x="arrow.labelX" :y="arrow.labelY" class="ra-cfg-edge__label">{{ arrow.label }}</text>
    </g>

    <g v-for="[id, pos] in Array.from(layout.nodes.entries())" :key="id" class="ra-cfg-node" :class="`is-${pos.kind}`">
      <rect
        :x="pos.x"
        :y="pos.y"
        :width="CFG_NODE_W"
        :height="CFG_NODE_H"
        rx="6"
      />
      <text :x="pos.x + TEXT_X" :y="pos.y + KIND_Y" class="ra-cfg-node__kind">
        {{ KIND_WORDS[pos.kind] ?? pos.kind }}
      </text>
      <text :x="pos.x + TEXT_X" :y="pos.y + LABEL_Y" class="ra-cfg-node__label">
        {{ truncate(pos.label, CFG_LABEL_CHARS) }}
      </text>
    </g>
  </PanZoomCanvas>
</template>
