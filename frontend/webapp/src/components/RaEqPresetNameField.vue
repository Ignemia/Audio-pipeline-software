<script setup lang="ts">
// Inline name field for saving and renaming a preset: Enter saves, Escape cancels.
import { onMounted, ref } from 'vue';
import { PRESET_NAME_MAX } from '../constants/eqPresetConstants';

const props = defineProps<{ initial: string; error: string; busy: boolean }>();
const emit = defineEmits<{ submit: [title: string]; cancel: [] }>();
const title = ref(props.initial);
const field = ref<HTMLInputElement | null>(null);

/** Hand over the trimmed name, unless it is empty or a change is running. */
function submit(): void {
  if (title.value.trim() && !props.busy) emit('submit', title.value.trim());
}

onMounted(() => field.value?.select());
</script>

<template>
  <!-- Typing a name changes no setting, so it must not reach the popup's preview handlers. -->
  <div class="ra-voice-preset-name" @input.stop @change.stop @keydown.esc.stop.prevent="emit('cancel')">
    <input id="ra-eq-preset-name-input" ref="field" v-model="title" type="text" class="ra-voice-preset-name__input"
      :maxlength="PRESET_NAME_MAX" placeholder="Preset name" aria-label="Preset name" @keydown.enter.prevent="submit">
    <button type="button" class="ra-eq__chip" :disabled="busy || !title.trim()" @click="submit">Save</button>
    <button type="button" class="ra-eq__chip" @click="emit('cancel')">Cancel</button>
    <span v-if="error" class="ra-voice-preset-name__error" role="alert">{{ error }}</span>
  </div>
</template>
