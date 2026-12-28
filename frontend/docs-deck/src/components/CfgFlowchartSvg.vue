<script setup lang="ts">
import { computed } from 'vue';
import type { CfgMethodDoc } from '../types/deck';
import { layoutCfg } from './cfgLayout';
import { truncate } from './svgGeometry';

const props = defineProps<{
  cfg: CfgMethodDoc;
}>();

const layout = computed(() => layoutCfg(props.cfg));
</script>

<template>
  <svg class="ra-cfg-svg" :viewBox="`0 0 ${layout.width} ${layout.height}`">
    <defs>
      <marker id="ra-cfg-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
        <polygon points="0 0, 8 3, 0 6" class="ra-cfg-arrow" />
      </marker>
    </defs>

    <g v-for="(edge, idx) in cfg.edges" :key="idx">
      <line
        v-if="layout.nodes.get(edge[0]) && layout.nodes.get(edge[1])"
        :x1="layout.nodes.get(edge[0])!.x + 100"
        :y1="layout.nodes.get(edge[0])!.y + 34"
        :x2="layout.nodes.get(edge[1])!.x + 100"
        :y2="layout.nodes.get(edge[1])!.y"
        class="ra-cfg-edge"
        marker-end="url(#ra-cfg-arrow)"
      />
      <text
        v-if="layout.nodes.get(edge[0]) && layout.nodes.get(edge[1])"
        :x="(layout.nodes.get(edge[0])!.x + layout.nodes.get(edge[1])!.x) / 2 + 106"
        :y="(layout.nodes.get(edge[0])!.y + 34 + layout.nodes.get(edge[1])!.y) / 2"
        class="ra-cfg-edge__label"
      >
        {{ edge[2] }}
      </text>
    </g>

    <g v-for="[id, pos] in Array.from(layout.nodes.entries())" :key="id" class="ra-cfg-node" :class="`is-${pos.kind}`">
      <rect
        :x="pos.x"
        :y="pos.y"
        width="200"
        height="34"
        rx="6"
      />
      <text :x="pos.x + 8" :y="pos.y + 13" class="ra-cfg-node__kind">
        {{ pos.kind.toUpperCase() }}
      </text>
      <text :x="pos.x + 8" :y="pos.y + 26" class="ra-cfg-node__label">
        {{ truncate(pos.label, 27) }}
      </text>
    </g>
  </svg>
</template>
