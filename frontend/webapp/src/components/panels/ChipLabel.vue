<script setup lang="ts">
// "Clean Room (-40 dB)" on two lines: the name, and below it what is in the brackets.
import { computed } from 'vue';
import { splitChipLabel } from '../../workstation/chipLabel';

const props = defineProps<{ text: string }>();
const label = computed(() => splitChipLabel(props.text));
</script>

<template>
  <span>{{ label.name }}</span><small v-if="label.detail">{{ label.detail }}</small>
</template>
