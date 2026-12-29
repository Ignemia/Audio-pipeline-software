<script setup lang="ts">
import { computed } from 'vue';
import RaModuleClassUml from './RaModuleClassUml.vue';
import { contentWords, type ModuleBox } from './moduleCanvasLayout';
import { truncate } from './svgGeometry';

const props = defineProps<{
  box: ModuleBox;
  tone: 'normal' | 'hot' | 'dim';
  selected: boolean;
}>();

const emit = defineEmits<{
  (e: 'toggle', moduleName: string): void;
  (e: 'hover', moduleName: string | null): void;
  (e: 'open-class', classId: string): void;
  (e: 'hover-class', classId: string | null): void;
}>();

const displayName = computed(() => truncate(props.box.mod.module, 30));
</script>

<template>
  <g
    class="ra-modcanvas-node"
    :class="{ 'is-hot': tone === 'hot', 'is-dim': tone === 'dim', 'is-selected': selected, 'is-expanded': box.expanded }"
    @mouseenter="emit('hover', box.mod.module)"
    @mouseleave="emit('hover', null)"
  >
    <rect :x="box.x" :y="box.y" :width="box.width" :height="box.height" rx="10" class="ra-modcanvas-node__frame" />
    <g
      class="ra-modcanvas-node__header"
      role="button"
      tabindex="0"
      :aria-label="`Module ${box.mod.module}`"
      :aria-expanded="box.expanded"
      @click.stop="emit('toggle', box.mod.module)"
      @keydown.enter="emit('toggle', box.mod.module)"
      @keydown.space.prevent="emit('toggle', box.mod.module)"
    >
      <title>{{ box.mod.module }} — click to {{ box.expanded ? 'collapse' : 'show its classes' }}</title>
      <rect :x="box.x" :y="box.y" :width="box.width" :height="box.expanded ? 40 : box.height" rx="10" class="ra-modcanvas-node__hit" />
      <text :x="box.x + 12" :y="box.y + 23" class="ra-modcanvas-node__name">{{ displayName }}</text>
      <text v-if="!box.expanded" :x="box.x + 12" :y="box.y + 43" class="ra-modcanvas-node__meta">
        {{ box.mod.layer }} · {{ contentWords(box.mod) }}
      </text>
      <text v-else :x="box.x + box.width - 12" :y="box.y + 23" text-anchor="end" class="ra-modcanvas-node__meta">
        {{ contentWords(box.mod) }} ▴
      </text>
      <text v-if="!box.expanded" :x="box.x + box.width - 12" :y="box.y + 23" text-anchor="end" class="ra-modcanvas-node__chev">▾</text>
    </g>
    <RaModuleClassUml
      v-if="box.expanded"
      :classes="box.classes"
      :links="box.innerLinks"
      @open-class="emit('open-class', $event)"
      @hover-class="emit('hover-class', $event)"
    />
  </g>
</template>
