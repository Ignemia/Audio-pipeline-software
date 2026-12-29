// An event listener that lives as long as the component that added it.
import { onBeforeUnmount, onMounted } from 'vue';

/** Listen to an event while the component is on the page. */
export function useListener<E extends Event>(target: EventTarget, type: string, handler: (event: E) => unknown, capture = false): void {
  const listener = handler as unknown as EventListener;
  onMounted(() => target.addEventListener(type, listener, capture));
  onBeforeUnmount(() => target.removeEventListener(type, listener, capture));
}
