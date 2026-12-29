<script setup lang="ts">
// One hint about this computer in the yellow box. ** marks bold words in the text.
import { computed } from 'vue';

const props = defineProps<{ text: string }>();
const parts = computed(() => props.text.split('**').map((words, index) => ({ words, isBold: index % 2 === 1 })));
</script>

<template>
  <div class="ra-warning ra-hardware-hint" role="status">
    <span><template v-for="(part, index) in parts" :key="index"><b v-if="part.isBold">{{ part.words }}</b><template v-else>{{ part.words }}</template></template></span>
  </div>
</template>
