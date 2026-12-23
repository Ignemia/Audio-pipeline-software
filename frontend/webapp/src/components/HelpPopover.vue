<script setup lang="ts">
import { computed } from 'vue';
import { PARAM_CLARIFICATIONS } from '../constants/clarifications';
import { closeHelp } from '../workstation/wsPopup';
import { ui } from '../workstation/wsState';

const data = computed(() => (ui.help ? PARAM_CLARIFICATIONS[ui.help.key] ?? null : null));
</script>

<template>
  <Teleport to="body">
    <div v-if="ui.help && data" class="ra-help-popover" :style="{ top: `${ui.help.top}px`, left: `${ui.help.left}px` }">
      <div class="ra-help-popover-header">
        <div class="ra-help-popover-title">💡 {{ data.title }}</div>
        <button class="ra-help-popover-close" @click="closeHelp()">✕</button>
      </div>
      <div class="ra-help-popover-desc">{{ data.desc }}</div>
      <div class="ra-help-impact-box">
        <div class="ra-impact-row">
          <span class="ra-impact-tag ra-tag-high">{{ data.higherTag ? `${data.higherTag}:` : '▲ Higher:' }}</span>
          <span>{{ data.higher }}</span>
        </div>
        <div class="ra-impact-row">
          <span class="ra-impact-tag ra-tag-low">{{ data.lowerTag ? `${data.lowerTag}:` : '▼ Lower:' }}</span>
          <span>{{ data.lower }}</span>
        </div>
      </div>
      <div class="ra-help-suggestions">
        <b>Suggestions:</b> <span class="ra-suggest-val">{{ data.suggestions }}</span>
      </div>
    </div>
  </Teleport>
</template>
