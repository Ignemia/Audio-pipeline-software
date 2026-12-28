<script setup lang="ts">
import { computed } from 'vue';
import type { CfgMethodDoc } from '../types/deck';
import { truncate } from './svgGeometry';

const props = defineProps<{
  cfg: CfgMethodDoc;
}>();

const laidOutNodes = computed(() => {
  const depth = new Map<number, number>();
  const children = new Map<number, number[]>();
  for (const [src, dst] of props.cfg.edges) {
    children.set(src, [...(children.get(src) ?? []), dst]);
  }
  depth.set(0, 0);
  const queue = [0];
  while (queue.length > 0) {
    const u = queue.shift()!;
    const d = depth.get(u) ?? 0;
    for (const v of children.get(u) ?? []) {
      if (!depth.has(v)) {
        depth.set(v, d + 1);
        queue.push(v);
      }
    }
  }
  const byRow = new Map<number, Array<[number, string, string]>>();
  for (const n of props.cfg.nodes) {
    const r = depth.get(n[0]) ?? 0;
    byRow.set(r, [...(byRow.get(r) ?? []), n]);
  }
  const out = new Map<number, { x: number; y: number; kind: string; label: string }>();
  for (const [row, items] of byRow.entries()) {
    items.forEach(([id, kind, label], col) => {
      out.set(id, { x: 40 + col * 240, y: 24 + row * 68, kind, label });
    });
  }
  return out;
});

const svgHeight = computed(() => {
  let maxY = 260;
  for (const pos of laidOutNodes.value.values()) maxY = Math.max(maxY, pos.y + 80);
  return maxY;
});

const svgWidth = computed(() => {
  let maxX = 680;
  for (const pos of laidOutNodes.value.values()) maxX = Math.max(maxX, pos.x + 240);
  return maxX;
});
</script>

<template>
  <svg class="ra-cfg-svg" :viewBox="`0 0 ${svgWidth} ${svgHeight}`">
    <defs>
      <marker id="ra-cfg-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
        <polygon points="0 0, 8 3, 0 6" class="ra-cfg-arrow" />
      </marker>
    </defs>

    <g v-for="(edge, idx) in cfg.edges" :key="idx">
      <line
        v-if="laidOutNodes.get(edge[0]) && laidOutNodes.get(edge[1])"
        :x1="laidOutNodes.get(edge[0])!.x + 100"
        :y1="laidOutNodes.get(edge[0])!.y + 34"
        :x2="laidOutNodes.get(edge[1])!.x + 100"
        :y2="laidOutNodes.get(edge[1])!.y"
        class="ra-cfg-edge"
        marker-end="url(#ra-cfg-arrow)"
      />
      <text
        v-if="laidOutNodes.get(edge[0]) && laidOutNodes.get(edge[1])"
        :x="(laidOutNodes.get(edge[0])!.x + laidOutNodes.get(edge[1])!.x) / 2 + 106"
        :y="(laidOutNodes.get(edge[0])!.y + 34 + laidOutNodes.get(edge[1])!.y) / 2"
        class="ra-cfg-edge__label"
      >
        {{ edge[2] }}
      </text>
    </g>

    <g v-for="[id, pos] in Array.from(laidOutNodes.entries())" :key="id" class="ra-cfg-node" :class="`is-${pos.kind}`">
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
