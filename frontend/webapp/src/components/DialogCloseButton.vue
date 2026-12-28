<script setup lang="ts">
defineProps<{ title: string }>();
</script>

<template>
  <button type="button" class="ra-dialog-close" :title="title" :aria-label="title">
    <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">
      <path d="M2 2l8 8M10 2l-8 8"></path>
    </svg>
  </button>
</template>
