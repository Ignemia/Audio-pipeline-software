// An event listener that lives as long as the component that added it.
import { onBeforeUnmount, onMounted } from 'vue';

export function useListener<E extends Event>(target: EventTarget, type: string, handler: (event: E) => unknown, capture = false): void {
  const listener = handler as unknown as EventListener;
  onMounted(() => target.addEventListener(type, listener, capture));
  onBeforeUnmount(() => target.removeEventListener(type, listener, capture));
}
