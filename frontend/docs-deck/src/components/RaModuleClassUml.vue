<script setup lang="ts">
import { METHOD_LINE, type ClassBox, type InnerLink } from './moduleCanvasLayout';

defineProps<{
  classes: ClassBox[];
  links: InnerLink[];
}>();

const emit = defineEmits<{
  (e: 'open-class', classId: string): void;
  (e: 'hover-class', classId: string | null): void;
}>();
</script>

<template>
  <g>
    <path
      v-for="link in links"
      :key="link.key"
      :d="link.d"
      class="ra-modcanvas-uml__link"
      :class="{ 'is-inherits': link.kind === 'inherits' }"
      :marker-end="link.kind === 'inherits' ? 'url(#ra-mc-arrow-inherit)' : 'url(#ra-mc-arrow-uses)'"
    />
    <g
      v-for="box in classes"
      :key="box.cls.id"
      class="ra-modcanvas-uml__class"
      role="button"
      tabindex="0"
      :aria-label="`Open class ${box.cls.name}`"
      @mouseenter="emit('hover-class', box.cls.id)"
      @mouseleave="emit('hover-class', null)"
      @focus="emit('hover-class', box.cls.id)"
      @blur="emit('hover-class', null)"
      @click.stop="emit('open-class', box.cls.id)"
      @keydown.enter="emit('open-class', box.cls.id)"
      @keydown.space.prevent="emit('open-class', box.cls.id)"
    >
      <title>{{ box.cls.name }}{{ box.cls.bases.length ? ` (${box.cls.bases.join(', ')})` : '' }} — open its flowcharts</title>
      <rect :x="box.x" :y="box.y" :width="box.width" :height="box.height" rx="6" class="ra-modcanvas-uml__box" />
      <rect :x="box.x" :y="box.y" :width="box.width" height="24" rx="6" class="ra-modcanvas-uml__head" />
      <text :x="box.x + 10" :y="box.y + 16" class="ra-modcanvas-uml__name">{{ box.title }}</text>
      <text
        v-for="(method, idx) in box.methods"
        :key="method + idx"
        :x="box.x + 10"
        :y="box.y + 40 + idx * METHOD_LINE"
        class="ra-modcanvas-uml__method"
      >
        {{ method }}
      </text>
      <text v-if="box.more > 0" :x="box.x + 10" :y="box.y + 40 + box.methods.length * METHOD_LINE" class="ra-modcanvas-uml__more">
        +{{ box.more }} more
      </text>
    </g>
  </g>
</template>
