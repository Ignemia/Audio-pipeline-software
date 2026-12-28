// Ask the server again at a fixed interval, for as long as somebody looks at the answer.
import { onBeforeUnmount, onMounted } from 'vue';

/** A repeated task that can be started and stopped. */
export interface Poller {
  start: () => void;
  stop: () => void;
}

/** A timer that runs the task until it is stopped. */
export function createPoller(task: () => unknown, intervalMs: number): Poller {
  let timer: number | null = null;
  /** Stop the timer, if one runs. */
  const stop = (): void => {
    if (timer !== null) window.clearInterval(timer);
    timer = null;
  };
  /** Start a fresh timer. */
  const start = (): void => {
    stop();
    timer = window.setInterval(() => void task(), intervalMs);
  };
  return { start, stop };
}

/** In a component: ask once when it opens, then regularly until it closes. */
export function usePolling(task: () => unknown, intervalMs: number, isWanted: () => boolean = () => true): void {
  const poller = createPoller(task, intervalMs);
  onMounted(() => {
    if (!isWanted()) return;
    void task();
    poller.start();
  });
  onBeforeUnmount(poller.stop);
}
