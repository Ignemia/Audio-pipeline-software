<script setup lang="ts">
defineProps<{
  visible: boolean;
  message: string;
  variant?: 'info' | 'success' | 'error';
  linkHref?: string;
  linkLabel?: string;
}>();
</script>

<template>
  <div
    v-if="visible"
    id="live-toast"
    class="ra-toast"
    :class="variant ? `is-${variant}` : ''"
  >
    <span>{{ message }}</span>
    <a v-if="linkHref && linkLabel" class="ra-btn ra-btn--sm ra-btn--primary" :href="linkHref">
      {{ linkLabel }}
    </a>
  </div>
</template>
