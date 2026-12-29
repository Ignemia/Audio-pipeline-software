<script setup lang="ts">
// The tiles of a live card: a label and a value each.
defineProps<{ pills: readonly { id: string; label: string; text: string }[] }>();
</script>

<template>
  <div class="ra-live-card__grid">
    <div v-for="pill in pills" :key="pill.id" class="ra-live-card__tile">
      <span class="ra-live-card__label"><span>{{ pill.label }}</span></span>
      <span :id="pill.id" class="ra-live-card__value">{{ pill.text }}</span>
    </div>
  </div>
</template>
