<script setup lang="ts">
import type { StatsTile } from '../workstation/statsView';

defineProps<{ tile: StatsTile }>();
</script>

<template>
  <section :id="`ra-stat-${tile.id}`" class="ra-stat-tile" :style="{ '--tile-colour': `var(${tile.colour})` }">
    <h2 class="ra-stat-tile__title">{{ tile.title }}</h2>
    <div class="ra-stat-tile__main">
      <span class="ra-stat-tile__value">{{ tile.value }}</span>
      <span class="ra-stat-tile__unit">{{ tile.unit }}</span>
    </div>
    <span class="ra-stat-tile__label" tabindex="0" :title="tile.help" :aria-description="tile.help">{{ tile.label }}</span>
    <div class="ra-stat-tile__rows">
      <div v-for="row in tile.rows" :key="row.name" class="ra-stat-tile__row" tabindex="0" :title="row.help" :aria-description="row.help">
        <span class="ra-stat-tile__row-name">{{ row.name }}</span>
        <span class="ra-stat-tile__row-value">{{ row.value }}</span>
      </div>
    </div>
  </section>
</template>
