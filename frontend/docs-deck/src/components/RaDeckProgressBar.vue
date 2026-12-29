<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  done: number;
  total: number;
}>();

const width = computed(() => `${props.total ? (props.done / props.total) * 100 : 0}%`);
</script>

<template>
  <div class="ra-deck-progress">
    <div class="ra-deck-progress__bar" :style="{ width }" />
  </div>
</template>
