// Draws again on every frame of the browser while a component is on the page.
import { onBeforeUnmount, onMounted } from 'vue';

export function useAnimationLoop(frame: () => void): void {
  let id: number | null = null;
  const tick = (): void => {
    frame();
    id = requestAnimationFrame(tick);
  };
  onMounted(() => {
    id = requestAnimationFrame(tick);
  });
  onBeforeUnmount(() => {
    if (id) cancelAnimationFrame(id);
  });
}
