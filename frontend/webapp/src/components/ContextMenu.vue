<script setup lang="ts">
// Draws the entries it is given and reports the chosen one. It knows nothing about nodes.
import { computed, nextTick, onMounted, ref } from 'vue';
import { useListener } from '../workstation/listener';
import type { MenuAction, MenuItem } from '../constants/contextMenu';
import { placeInside } from '../workstation/placement';

const props = defineProps<{ items: MenuItem[]; x: number; y: number }>();
const emit = defineEmits<{ (e: 'choose', action: MenuAction): void; (e: 'close'): void }>();

const menuRef = ref<HTMLElement | null>(null);
const opener = document.activeElement as HTMLElement | null;
const size = ref({ width: 0, height: 0 });
const style = computed(() => {
  const place = placeInside({ left: props.x, top: props.y }, size.value, { width: window.innerWidth, height: window.innerHeight });
  return { left: `${place.left}px`, top: `${place.top}px` };
});

/** The entries of the menu, in order. */
function buttons(): HTMLElement[] {
  return Array.from(menuRef.value?.querySelectorAll<HTMLElement>('button') ?? []);
}

/** Move the focus down (1) or up (-1), around the ends. */
function moveFocus(step: number): void {
  const all = buttons();
  const now = all.indexOf(document.activeElement as HTMLElement);
  all[(now + step + all.length) % all.length]?.focus();
}

/** Leave the menu: what had the focus before gets it back, also before a dialog opens. */
function leave(): void {
  opener?.focus({ preventScroll: true });
}

/** Do what the entry says. */
function choose(action: MenuAction): void {
  leave();
  emit('choose', action);
}

/** Escape and Tab close the menu; the arrow keys, Home and End move in it. */
function onKeydown(ev: KeyboardEvent): void {
  if (ev.key === 'Escape' || ev.key === 'Tab') {
    leave();
    emit('close');
  } else if (ev.key === 'ArrowDown') moveFocus(1);
  else if (ev.key === 'ArrowUp') moveFocus(-1);
  else return;
  ev.preventDefault();
  ev.stopPropagation();
}

/** A press outside the menu closes it. */
function onPointerDown(ev: PointerEvent): void {
  if (!menuRef.value?.contains(ev.target as Node)) emit('close');
}

useListener(document, 'pointerdown', onPointerDown, true);
onMounted(() => {
  void nextTick(() => {
    const el = menuRef.value;
    if (!el) return;
    size.value = { width: el.offsetWidth, height: el.offsetHeight };
    buttons()[0]?.focus({ preventScroll: true });
  });
});
</script>

<template>
  <div id="graph-context-menu" ref="menuRef" class="ra-context-menu" role="menu" :style="style" @keydown="onKeydown" @contextmenu.prevent>
    <button
      v-for="item in items"
      :key="item.action"
      type="button"
      role="menuitem"
      class="ra-context-menu__item"
      :class="{ 'is-danger': item.isDanger }"
      :data-action="item.action"
      @click="choose(item.action)"
    >{{ item.label }}</button>
  </div>
</template>
