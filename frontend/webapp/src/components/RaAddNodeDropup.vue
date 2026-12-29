<script setup lang="ts">
import { computed, ref } from 'vue';
import { addNodeSections } from '../constants/addNodeMenu';
import { GRAPH_TOOL_LABELS, RESET_WIRING_LOSS, RESET_WIRING_QUESTION } from '../constants/contextMenu';
import { NODE_CATALOG_META } from '../constants/pipelineDefaults';
import type { NodeId } from '../types/pipeline';
import { isNodeLocked } from '../workstation/appFacts';
import { useListener } from '../workstation/listener';
import { addBlockedReason, autoArrangeNodes, addNode, removeNode, resetDefaultWiring } from '../workstation/wsGraph';
import { isNodeActive, ui } from '../workstation/wsState';
import RaConfirmButton from './RaConfirmButton.vue';

const wrapperRef = ref<HTMLElement | null>(null);
const openButtonRef = ref<HTMLElement | null>(null);

const sections = computed(() => addNodeSections((id) => addBlockedReason(id)?.menu ?? null));

/** What the button of a menu entry shows. */
function badge(id: NodeId): { cls: string; text: string; spoken: string; disabled: boolean } {
  const { title } = NODE_CATALOG_META[id];
  if (addBlockedReason(id) !== null) return { cls: 'ra-add-node__action--locked', text: '🔒 Locked', spoken: `${title}: locked`, disabled: true };
  return isNodeActive(id)
    ? { cls: 'ra-add-node__action--remove', text: 'Remove', spoken: `Remove ${title}`, disabled: false }
    : { cls: 'ra-add-node__action--add', text: '+ Add', spoken: `Add ${title}`, disabled: false };
}

/** Only the button removes a node; a click on its row does nothing then. */
function onRow(id: NodeId): void {
  if (!isNodeActive(id) || isNodeLocked(id)) addNode(id);
}

/** Add the node, or remove it when it is on the canvas. */
function onButton(id: NodeId): void {
  if (isNodeActive(id)) removeNode(id);
  else addNode(id);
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

/** Escape closes the menu; a focus inside it goes to the button, or it would be lost with the menu. */
function onKey(ev: KeyboardEvent): void {
  if (ev.key !== 'Escape' || !ui.dropupOpen) return;
  if (wrapperRef.value?.contains(document.activeElement)) openButtonRef.value?.focus({ preventScroll: true });
  ui.dropupOpen = false;
}

useListener(document, 'pointerdown', onDocPointerDown);
useListener(document, 'keydown', onKey);
</script>

<template>
  <div id="ra-add-node-wrapper" ref="wrapperRef" class="ra-add-node">
    <button id="ra-btn-add-node" ref="openButtonRef" type="button" class="ra-add-node__open" :class="{ 'is-open': ui.dropupOpen }" title="Add filter" aria-label="Add filter" aria-controls="ra-node-dropup-menu" :aria-expanded="ui.dropupOpen" @click="toggleDropup">
      <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"></path></svg>
    </button>
    <div id="ra-node-dropup-menu" class="ra-add-node__menu" :class="{ 'is-open': ui.dropupOpen }">
      <div class="ra-add-node__header">
        <div class="ra-add-node__title">Audio Filters</div>
        <div class="ra-add-node__subtitle">Click a filter to add it. Filters with a ✓ are on the canvas.</div>
      </div>

      <template v-for="section in sections" :key="section.title">
        <div class="ra-add-node__section">{{ section.title }}</div>
        <div
          v-for="entry in section.entries"
          :key="entry.id"
          class="ra-add-node__item"
          :class="{ 'is-disabled': badge(entry.id).disabled, 'is-in-canvas': isNodeActive(entry.id) && !isNodeLocked(entry.id) }"
          @click="onRow(entry.id)"
        >
          <div class="ra-add-node__item-left">
            <span class="ra-add-node__icon">{{ entry.icon }}</span>
            <div class="ra-add-node__item-info">
              <div class="ra-add-node__item-name"><span>{{ isNodeActive(entry.id) && !isNodeLocked(entry.id) ? `✓ ${entry.name}` : entry.name }}</span><span v-if="entry.tag" class="ra-add-node__tag" :class="entry.tag.cls">{{ entry.tag.text }}</span></div>
              <div v-if="badge(entry.id).disabled" class="ra-add-node__item-desc">🔒 <em>{{ entry.desc }}</em></div>
              <div v-else class="ra-add-node__item-desc">{{ entry.desc }}</div>
            </div>
          </div>
          <button type="button" class="ra-add-node__action" :class="badge(entry.id).cls" :aria-label="badge(entry.id).spoken" :disabled="badge(entry.id).disabled" @click.stop="onButton(entry.id)">{{ badge(entry.id).text }}</button>
        </div>
      </template>

      <div class="ra-add-node__section">Canvas &amp; Graph Tools</div>
      <div class="ra-add-node__tools">
        <button type="button" class="ra-add-node__tool" @click="autoArrangeNodes()">📐 {{ GRAPH_TOOL_LABELS.arrange }}</button>
        <RaConfirmButton class="ra-add-node__tool" :label="`🔄 ${GRAPH_TOOL_LABELS.resetWiring}`" :question="RESET_WIRING_QUESTION" :title="RESET_WIRING_LOSS" @confirm="resetDefaultWiring()" />
      </div>
    </div>
  </div>
</template>
