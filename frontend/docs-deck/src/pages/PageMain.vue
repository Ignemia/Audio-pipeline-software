<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import * as THREE from 'three';
import { RaPillBadge } from '@shared/index';
import { DECK_TITLE } from '../deckTitle';
import type { DeckMetadata, DeckPageId, PhaseSummary } from '../types/deck';

defineProps<{
  phases: PhaseSummary[];
  metadata: DeckMetadata;
}>();

const emit = defineEmits<{
  (e: 'navigate', target: { page: DeckPageId; p?: string }): void;
}>();

const threeMount = ref<HTMLElement | null>(null);
let renderer: THREE.WebGLRenderer | null = null;
let rafId = 0;

onMounted(() => {
  try {
    const el = threeMount.value;
    if (!el) return;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, 220 / 90, 0.1, 100);
    camera.position.z = 5;
    renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(220, 90);
    el.appendChild(renderer.domElement);
    const knot = new THREE.Mesh(
      new THREE.TorusKnotGeometry(1.1, 0.28, 64, 12),
      new THREE.MeshBasicMaterial({ color: 0x5e72e4, wireframe: true })
    );
    scene.add(knot);
    const tick = (): void => {
      if (!renderer) return;
      knot.rotation.y += 0.01;
      knot.rotation.x += 0.006;
      renderer.render(scene, camera);
      rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
  } catch { /* fallback on software WebGL unavailable */ }
});

onBeforeUnmount(() => {
  if (rafId) cancelAnimationFrame(rafId);
  renderer?.dispose();
});
</script>

<template>
  <div class="ra-ctrl-stack">
    <section class="ra-deck-hero">
      <div>
        <h2>{{ DECK_TITLE }}</h2>
        <p class="ra-text-dim">
          Live AST-synchronized documentation deck tracking {{ metadata.phase_count }} Phases, {{ metadata.milestone_count }} Milestones, Class UML, Function Flowcharts, and Module Data Flows.
        </p>
        <div class="ra-flex-row" style="margin-top: 10px">
          <RaPillBadge :label="`${metadata.phase_count} Phases`" tone="accent" />
          <RaPillBadge :label="`${metadata.milestone_count} Milestones`" tone="ok" />
          <RaPillBadge :label="`${metadata.class_count} AST Classes`" tone="neutral" />
          <RaPillBadge :label="`${metadata.module_count} Modules`" tone="neutral" />
          <RaPillBadge :label="`${metadata.edge_count} UML Edges`" tone="neutral" />
        </div>
      </div>
      <div ref="threeMount" />
    </section>

    <section class="ra-deck-grid">
      <article
        v-for="phase in phases"
        :key="phase.id"
        class="ra-deck-card is-clickable"
        @click="emit('navigate', { page: 'phase', p: phase.id })"
      >
        <div class="ra-flex-row" style="justify-content: space-between">
          <strong>Phase {{ phase.number }}</strong>
          <RaPillBadge
            :label="`${phase.done_count} / ${phase.total_count} Done`"
            :tone="phase.done_count === phase.total_count && phase.total_count > 0 ? 'ok' : phase.done_count > 0 ? 'warn' : 'neutral'"
          />
        </div>
        <h3>{{ phase.title }}</h3>
        <p class="ra-text-dim">{{ phase.goal }}</p>
        <div class="ra-deck-progress">
          <div
            class="ra-deck-progress__bar"
            :style="{ width: `${phase.total_count ? (phase.done_count / phase.total_count) * 100 : 0}%` }"
          />
        </div>
      </article>
    </section>
  </div>
</template>
