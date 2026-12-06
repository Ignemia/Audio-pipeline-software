<script setup lang="ts">
import { computed } from 'vue';
import { RaPillBadge } from '@shared/index';
import type { DecodedClass, DeckPageId, ModuleEntry } from '../types/deck';

const props = defineProps<{
  modules: ModuleEntry[];
  classes: DecodedClass[];
  selectedMod?: string;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; mod?: string; cls?: number }): void;
}>();

const activeMod = computed(
  () => props.modules.find((m) => m.module === props.selectedMod) ?? props.modules[0] ?? null
);

const moduleClasses = computed(() =>
  activeMod.value ? props.classes.filter((c) => activeMod.value!.class_ids.includes(c.id)) : []
);
</script>

<template>
  <div class="ra-uml-split">
    <aside class="ra-uml-sidebar">
      <strong>Modules ({{ modules.length }})</strong>
      <div
        v-for="mod in modules"
        :key="mod.module"
        class="ra-uml-list-item"
        :class="{ 'is-selected': activeMod?.module === mod.module }"
        @click="emit('navigate', { page: 'module', mod: mod.module })"
      >
        <strong class="ra-mono">{{ mod.module }}</strong>
        <span class="ra-text-dim">{{ mod.layer }} · {{ mod.class_ids.length }} classes</span>
      </div>
    </aside>

    <section v-if="activeMod" class="ra-uml-canvas-wrap">
      <div class="ra-flex-row" style="justify-content: space-between">
        <div>
          <h3 class="ra-mono">{{ activeMod.module }}</h3>
          <span class="ra-text-dim">{{ activeMod.layer }}</span>
        </div>
        <div class="ra-flex-row">
          <RaPillBadge :label="`${activeMod.inputs.length} Inputs`" tone="accent" />
          <RaPillBadge :label="`${activeMod.class_ids.length} Classes`" tone="ok" />
          <RaPillBadge :label="`${activeMod.outputs.length} Outputs`" tone="neutral" />
        </div>
      </div>

      <svg class="ra-uml-svg" viewBox="0 0 840 340">
        <text x="24" y="24" fill="#38bdf8" font-size="11" font-weight="700">INPUTS / DEPENDENCIES</text>
        <text x="340" y="24" fill="#2dce89" font-size="11" font-weight="700">INTERNAL CLASSES</text>
        <text x="650" y="24" fill="#fb6340" font-size="11" font-weight="700">CONSUMERS / OUTPUTS</text>

        <g v-for="(inp, idx) in activeMod.inputs.slice(0, 8)" :key="inp" style="cursor: pointer" @click="emit('navigate', { page: 'module', mod: inp })">
          <line :x1="210" :y1="56 + idx * 34" x2="310" y2="165" stroke="#38bdf8" stroke-width="1.4" opacity="0.65" />
          <rect x="20" :y="40 + idx * 34" width="190" height="28" rx="6" fill="#12151d" stroke="#262c3b" />
          <text x="30" :y="58 + idx * 34" fill="#e2e8f0" font-size="10" font-family="monospace">{{ inp }}</text>
        </g>

        <g
          v-for="(cls, idx) in moduleClasses.slice(0, 8)"
          :key="cls.id"
          style="cursor: pointer"
          @click="emit('navigate', { page: 'uml', cls: cls.id })"
        >
          <rect x="310" :y="40 + idx * 34" width="210" height="28" rx="6" fill="#1f2533" stroke="#2dce89" />
          <text x="320" :y="58 + idx * 34" fill="#ffffff" font-size="11" font-weight="700">{{ cls.name }}</text>
        </g>

        <g v-for="(outMod, idx) in activeMod.outputs.slice(0, 8)" :key="outMod" style="cursor: pointer" @click="emit('navigate', { page: 'module', mod: outMod })">
          <line x1="520" y1="165" :x2="630" :y2="56 + idx * 34" stroke="#fb6340" stroke-width="1.4" opacity="0.65" />
          <rect x="630" :y="40 + idx * 34" width="190" height="28" rx="6" fill="#12151d" stroke="#262c3b" />
          <text x="640" :y="58 + idx * 34" fill="#e2e8f0" font-size="10" font-family="monospace">{{ outMod }}</text>
        </g>
      </svg>
    </section>
  </div>
</template>
