<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import { PARAM_CLARIFICATIONS, type ParamClarification } from '../constants/clarifications';
import { COMPACT_BELOW } from '../constants/windowLayout';
import { useListener } from '../workstation/listener';
import { placeBeside } from '../workstation/placement';
import { useDialogFocus } from '../workstation/dialogFocus';
import { closeHelp } from '../workstation/helpBox';
import { ui } from '../workstation/wsState';
import RaDialogCloseButton from './RaDialogCloseButton.vue';

const data = computed((): ParamClarification | null => (ui.help ? PARAM_CLARIFICATIONS[ui.help.key] ?? null : null));

/** The box hangs outside the app window, so it looks at the height of the whole page. */
const lowPage = window.matchMedia(`(max-height: ${COMPACT_BELOW.height}px)`);
const isLow = ref(lowPage.matches);
useListener(lowPage, 'change', () => (isLow.value = lowPage.matches));

const boxRef = ref<HTMLElement | null>(null);
const style = ref<Record<string, string>>({});

/** The box is measured first, because its height depends on the text. */
async function place(): Promise<void> {
  await nextTick();
  if (!boxRef.value || !ui.help) return;
  const box = { width: boxRef.value.offsetWidth, height: boxRef.value.offsetHeight };
  const spot = placeBeside(ui.help.anchor, box, { width: window.innerWidth, height: window.innerHeight });
  style.value = { left: `${spot.left}px`, top: `${spot.top}px` };
}

watch(() => ui.help, place);
useDialogFocus(boxRef, () => ui.help !== null);
</script>

<template>
  <Teleport to="body">
    <div v-if="ui.help && data" ref="boxRef" class="ra-help-popover" role="dialog" aria-labelledby="ra-help-title" tabindex="-1" :class="{ 'is-compact': isLow }" :style="style">
      <div class="ra-help-popover__header">
        <div id="ra-help-title" class="ra-help-popover__title">💡 {{ data.title }}</div>
        <RaDialogCloseButton title="Close" @click="closeHelp()" />
      </div>
      <div class="ra-help-popover__text">{{ data.desc }}</div>
      <div class="ra-help-popover__impact">
        <div class="ra-help-popover__impact-row">
          <span class="ra-help-popover__impact-tag ra-help-popover__impact-tag--high">{{ data.higherTag ? `${data.higherTag}:` : '▲ Higher:' }}</span>
          <span>{{ data.higher }}</span>
        </div>
        <div class="ra-help-popover__impact-row">
          <span class="ra-help-popover__impact-tag ra-help-popover__impact-tag--low">{{ data.lowerTag ? `${data.lowerTag}:` : '▼ Lower:' }}</span>
          <span>{{ data.lower }}</span>
        </div>
      </div>
      <div class="ra-help-popover__suggestions">
        🎯 Suggested: <span class="ra-help-popover__suggestion">{{ data.suggestions }}</span>
      </div>
    </div>
  </Teleport>
</template>
