// Ask the server again at a fixed interval, for as long as somebody looks at the answer.
import { onBeforeUnmount, onMounted } from 'vue';

export interface Poller {
  start: () => void;
  stop: () => void;
}

export function createPoller(task: () => unknown, intervalMs: number): Poller {
  let timer: number | null = null;
  const stop = (): void => {
    if (timer !== null) window.clearInterval(timer);
    timer = null;
  };
  const start = (): void => {
    stop();
    timer = window.setInterval(() => void task(), intervalMs);
  };
  return { start, stop };
}

// In a component: ask once when it opens, then regularly until it closes.
export function usePolling(task: () => unknown, intervalMs: number, isWanted: () => boolean = () => true): void {
  const poller = createPoller(task, intervalMs);
  onMounted(() => {
    if (!isWanted()) return;
    void task();
    poller.start();
  });
  onBeforeUnmount(poller.stop);
}
