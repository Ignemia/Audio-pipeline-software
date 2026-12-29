<script setup lang="ts">
import { computed, ref } from 'vue';
import { addNodeSections } from '../constants/addNodeMenu';
import { GRAPH_TOOL_LABELS } from '../constants/contextMenu';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import type { NodeId } from '../types/pipeline';
import { isNodeLocked } from '../workstation/appFacts';
import { useListener } from '../workstation/listener';
import { addBlockedReason, autoArrangeNodes, resetDefaultWiring, toggleNode } from '../workstation/wsGraph';
import { isNodeActive, ui } from '../workstation/wsState';

const wrapperRef = ref<HTMLElement | null>(null);

const sections = computed(() => addNodeSections((id) => addBlockedReason(id)?.menu ?? null));

/** What the button of a menu entry shows. */
function badge(id: NodeId): { cls: string; text: string; spoken: string; disabled: boolean } {
  const { title } = NODE_CATALOG_META[id];
  if (addBlockedReason(id) !== null) return { cls: 'ra-btn-locked', text: '🔒 Locked', spoken: `${title}: locked`, disabled: true };
  return isNodeActive(id)
    ? { cls: 'ra-btn-remove', text: '✓ Active', spoken: `Remove ${title}`, disabled: false }
    : { cls: 'ra-btn-add', text: '+ Add', spoken: `Add ${title}`, disabled: false };
}

/** Open or close the menu from its button. */
function toggleDropup(ev: MouseEvent): void {
  ev.stopPropagation();
  ui.dropupOpen = !ui.dropupOpen;
}

/** A press outside the menu closes it. */
function onDocPointerDown(ev: PointerEvent): void {
  if (wrapperRef.value && !wrapperRef.value.contains(ev.target as Node)) ui.dropupOpen = false;
}

/** Escape closes the menu. */
function onKey(ev: KeyboardEvent): void {
  if (ev.key === 'Escape') ui.dropupOpen = false;
}

useListener(document, 'pointerdown', onDocPointerDown);
useListener(document, 'keydown', onKey);
</script>

<template>
  <div id="add-node-wrapper" ref="wrapperRef" class="ra-add-node-wrapper">
    <button id="btn-add-node" type="button" class="ra-btn-add-node" :class="{ 'is-open': ui.dropupOpen }" title="Add Audio Filter / Processing Node" aria-label="Add node" aria-controls="node-dropup-menu" :aria-expanded="ui.dropupOpen" @click="toggleDropup">
      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"></path></svg>
    </button>
    <div id="node-dropup-menu" class="ra-node-dropup-menu" :class="{ 'is-open': ui.dropupOpen }">
      <div class="ra-dropup-header">
        <div class="ra-dropup-title">Audio Processing Nodes</div>
        <div class="ra-dropup-sub">Click to add or toggle pipeline filters</div>
      </div>

      <template v-for="section in sections" :key="section.title">
        <div class="ra-dropup-section-label">{{ section.title }}</div>
        <div
          v-for="entry in section.entries"
          :key="entry.id"
          class="ra-dropup-item"
          :class="{ 'is-disabled': badge(entry.id).disabled, 'is-in-canvas': isNodeActive(entry.id) && !isNodeLocked(entry.id) }"
          @click="toggleNode(entry.id)"
        >
          <div class="ra-dropup-item-left">
            <span class="ra-dropup-icon">{{ entry.icon }}</span>
            <div class="ra-dropup-item-info">
              <div class="ra-dropup-item-name"><span>{{ entry.name }}</span><span v-if="entry.tag" class="ra-dropup-tag" :class="entry.tag.cls">{{ entry.tag.text }}</span></div>
              <div v-if="badge(entry.id).disabled" class="ra-dropup-item-desc">🔒 <em>{{ entry.desc }}</em></div>
              <div v-else class="ra-dropup-item-desc">{{ entry.desc }}</div>
            </div>
          </div>
          <button type="button" class="ra-dropup-action-btn" :class="badge(entry.id).cls" :aria-label="badge(entry.id).spoken" :disabled="badge(entry.id).disabled">{{ badge(entry.id).text }}</button>
        </div>
      </template>

      <div class="ra-dropup-section-label">Canvas &amp; Graph Tools</div>
      <div class="ra-dropup-tools">
        <button type="button" class="ra-dropup-tool-btn" @click="autoArrangeNodes()">📐 {{ GRAPH_TOOL_LABELS.arrange }}</button>
        <button type="button" class="ra-dropup-tool-btn" @click="resetDefaultWiring()">🔄 {{ GRAPH_TOOL_LABELS.resetWiring }}</button>
      </div>
    </div>
  </div>
</template>
