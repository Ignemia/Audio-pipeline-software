<script setup lang="ts">
import { computed } from 'vue';
import { richTokens } from './richTextTokens';

const props = defineProps<{
  text: string;
  /** Set inside a card that is itself a link, where no second link may stand. */
  noLinks?: boolean;
}>();

const tokens = computed(() => richTokens(props.text));

/** Only web addresses can be followed; a path in the repository is not served with the deck. */
function isWebAddress(href: string | undefined): boolean {
  return /^https?:\/\//.test(href ?? '');
}
</script>

<template>
  <template v-for="(token, i) in tokens" :key="i">
    <code v-if="token.kind === 'code'" class="ra-rich__code">{{ token.text }}</code>
    <strong v-else-if="token.kind === 'bold'"><RaRichText :text="token.text" :no-links="noLinks" /></strong>
    <em v-else-if="token.kind === 'italic'"><RaRichText :text="token.text" :no-links="noLinks" /></em>
    <a v-else-if="token.kind === 'link' && !noLinks && isWebAddress(token.href)" :href="token.href" target="_blank" rel="noopener">
      <RaRichText :text="token.text" no-links />
    </a>
    <span v-else-if="token.kind === 'link'" :title="token.href"><RaRichText :text="token.text" no-links /></span>
    <template v-else>{{ token.text }}</template>
  </template>
</template>
