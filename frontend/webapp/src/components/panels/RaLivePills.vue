<script setup lang="ts">
// The tiles of a live card: a label and a value each.
defineProps<{ pills: readonly { id: string; label: string; text: string }[] }>();
</script>

<template>
  <div class="ra-live-card__grid">
    <div v-for="p in pills" :key="p.id" class="ra-live-card__tile">
      <span class="ra-live-card__label"><span>{{ p.label }}</span></span>
      <span :id="p.id" class="ra-live-card__value">{{ p.text }}</span>
    </div>
  </div>
</template>
