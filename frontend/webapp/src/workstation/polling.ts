// Ask the server again at a fixed interval, for as long as somebody looks at the answer.
import { onBeforeUnmount, onMounted } from 'vue';

/** A repeated task that can be started and stopped. */
export interface Poller {
  /** Run the task now, unless it still runs. */
  ask: () => void;
  start: () => void;
  stop: () => void;
}

/** A timer that runs the task until it is stopped; while one run waits for its answer no other starts. */
export function createPoller(task: () => unknown, intervalMs: number): Poller {
  let timer: number | null = null;
  let isAsking = false;
  /** Run the task and wait for its end. */
  const run = async (): Promise<void> => {
    if (isAsking) return;
    isAsking = true;
    try {
      await task();
    } finally {
      isAsking = false;
    }
  };
  /** Run the task; nobody waits for it. */
  const ask = (): void => void run();
  /** Stop the timer, if one runs. */
  const stop = (): void => {
    if (timer !== null) window.clearInterval(timer);
    timer = null;
  };
  /** Start a fresh timer. */
  const start = (): void => {
    stop();
    timer = window.setInterval(ask, intervalMs);
  };
  return { ask, start, stop };
}

/** In a component: ask once when it opens, then regularly until it closes. */
export function usePolling(task: () => unknown, intervalMs: number, isWanted: () => boolean = () => true): void {
  const poller = createPoller(task, intervalMs);
  onMounted(() => {
    if (!isWanted()) return;
    poller.ask();
    poller.start();
  });
  onBeforeUnmount(poller.stop);
}
