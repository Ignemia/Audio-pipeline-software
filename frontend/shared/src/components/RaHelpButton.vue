<script setup lang="ts">
import { ref } from 'vue';
import type { ClarificationItem } from '../types/common';

const props = defineProps<{
  item?: ClarificationItem;
}>();

const open = ref(false);
const popStyle = ref<{ left: string; top: string }>({ left: '20px', top: '20px' });

function toggleHelp(ev: MouseEvent): void {
  if (!props.item) return;
  open.value = !open.value;
  if (open.value && ev.currentTarget instanceof HTMLElement) {
    const rect = ev.currentTarget.getBoundingClientRect();
    const left = Math.min(window.innerWidth - 310, Math.max(12, rect.left));
    const top = Math.min(window.innerHeight - 160, rect.bottom + 6);
    popStyle.value = { left: `${left}px`, top: `${top}px` };
  }
}
</script>

<template>
  <span class="ra-help-wrap" @mouseleave="open = false">
    <button type="button" class="ra-help-btn" title="Parameter Help" @click.stop="toggleHelp">?</button>
    <div v-if="open && item" class="ra-help-popover" :style="popStyle">
      <strong>{{ item.title }}</strong>
      <p>{{ item.text }}</p>
      <p v-if="item.tip" class="ra-text-dim">{{ item.tip }}</p>
    </div>
  </span>
</template>
