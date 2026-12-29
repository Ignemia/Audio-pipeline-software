<script setup lang="ts">
import { ref } from 'vue';
import { useDialogFocus } from '../workstation/dialogFocus';
import RaDialogCloseButton from './RaDialogCloseButton.vue';

const props = defineProps<{
  open: boolean;
  /** Element id of the title; it names the dialog for screen readers. */
  titleId: string;
  /** Text of the title; the `heading` slot replaces it. */
  title?: string;
  closeTitle: string;
  windowId?: string;
  windowClass?: string | Record<string, boolean>;
  headerClass?: string | Record<string, boolean>;
}>();
const emit = defineEmits<{ close: [] }>();

const dialog = ref<HTMLElement | null>(null);

useDialogFocus(dialog, () => props.open);
</script>

<template>
  <div class="ra-modal-overlay" :class="{ 'is-open': open }">
    <div :id="windowId" ref="dialog" class="ra-modal-window" :class="windowClass" role="dialog" aria-modal="true" :aria-labelledby="titleId" tabindex="-1">
      <div class="ra-modal-header" :class="headerClass">
        <slot name="heading">
          <div :id="titleId" class="ra-modal-title">{{ title }}</div>
        </slot>
        <RaDialogCloseButton :title="closeTitle" @click="emit('close')" />
      </div>
      <slot />
    </div>
  </div>
</template>
