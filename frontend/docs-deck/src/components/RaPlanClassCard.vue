<script setup lang="ts">
import { RaPillBadge, type PillTone } from '@shared/index';
import type { PlanChange, PlanClass } from '../types/plan';

const CHANGE_TONE: Record<PlanChange, PillTone> = {
  new: 'ok',
  edit: 'warn',
  existing: 'neutral',
};

defineProps<{
  cls: PlanClass;
  codeClassId?: string;
}>();

const emit = defineEmits<{
  (e: 'open-uml', classId: string): void;
}>();
</script>

<template>
  <article class="ra-deck-card ra-plan-card">
    <div class="ra-flex-row ra-flex-row--between">
      <strong>{{ cls.name }}</strong>
      <div class="ra-flex-row">
        <RaPillBadge :label="cls.stereotype" tone="accent" />
        <RaPillBadge :label="cls.change" :tone="CHANGE_TONE[cls.change]" />
        <button v-if="codeClassId !== undefined" type="button" class="ra-btn ra-btn--sm" @click="emit('open-uml', codeClassId)">✓ In code → UML</button>
      </div>
    </div>
    <code class="ra-plan-mono">{{ cls.module }}</code>
    <p class="ra-text-dim">{{ cls.doc }}</p>
    <ul v-if="cls.attributes.length" class="ra-plan-attr-list">
      <li v-for="(attribute, i) in cls.attributes" :key="i"><code class="ra-plan-mono">{{ attribute }}</code></li>
    </ul>
    <table v-if="cls.methods.length" class="ra-plan-table">
      <thead>
        <tr><th>Method</th><th>Signature</th><th>Purpose</th></tr>
      </thead>
      <tbody>
        <tr v-for="method in cls.methods" :key="method.name">
          <td><code class="ra-plan-mono">{{ method.name }}</code></td>
          <td><code class="ra-plan-mono">{{ method.signature }}</code></td>
          <td>{{ method.doc }}</td>
        </tr>
      </tbody>
    </table>
  </article>
</template>
