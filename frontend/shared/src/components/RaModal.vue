<script setup lang="ts">
withDefaults(
  defineProps<{
    open: boolean;
    title: string;
    modalId?: string;
    panelId?: string;
    titleId?: string;
    wide?: boolean;
  }>(),
  {
    modalId: undefined,
    panelId: undefined,
    titleId: undefined,
    wide: false,
  }
);

const emit = defineEmits<{
  (e: 'close'): void;
}>();
</script>

<template>
  <div v-if="open" :id="modalId" class="ra-modal" role="dialog" aria-modal="true">
    <div class="ra-modal__backdrop" @click="emit('close')" />
    <div :id="panelId" class="ra-modal__panel" :class="{ 'is-wide': wide }">
      <div class="ra-modal__header">
        <div class="ra-flex-row">
          <h3 :id="titleId" class="ra-modal__title">{{ title }}</h3>
          <slot name="header-extra" />
        </div>
        <slot name="header-actions" />
      </div>
      <div class="ra-modal__body">
        <slot />
      </div>
      <div v-if="$slots.footer" class="ra-modal__footer">
        <slot name="footer" />
      </div>
    </div>
  </div>
</template>
