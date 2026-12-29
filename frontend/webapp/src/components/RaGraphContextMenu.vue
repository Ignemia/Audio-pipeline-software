<script setup lang="ts">
// The right-click menu of the graph. It lies over the whole page, so it closes as soon as the graph moves or leaves.
import { watch } from 'vue';
import { closeContextMenu, contextMenu, runMenuAction } from '../workstation/contextMenu';
import { useListener } from '../workstation/listener';
import { activeTab } from '../workstation/useAppTab';
import { showsGraph } from '../workstation/viewRules';
import RaContextMenu from './RaContextMenu.vue';

// The address can change without a click.
watch(activeTab, (tab) => !showsGraph(tab) && closeContextMenu());
// A scroll event stays at the element that scrolls, so it is caught on its way down.
useListener(document, 'scroll', closeContextMenu, true);
</script>

<template>
  <Teleport to="body">
    <RaContextMenu v-if="contextMenu.target" :key="`${contextMenu.x}-${contextMenu.y}-${contextMenu.items[0]?.action}`" :items="contextMenu.items" :x="contextMenu.x" :y="contextMenu.y" @choose="runMenuAction" @close="closeContextMenu()" />
  </Teleport>
</template>
