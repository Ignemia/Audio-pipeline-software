// Rate limit for updates sent while dragging (GUI_SPECIFICATION EQ-U3).
/** The time and the timer of the throttle; a test gives its own. */
export interface ThrottleClock {
  now(): number;
  schedule(callback: () => void, delayMs: number): void;
}

/** push: send soon; flush: send the waiting value now; cancel: drop the waiting value. */
export interface Throttle<T> {
  push(value: T): void;
  flush(): void;
  cancel(): void;
}

/** Sends at most once per interval and never drops the last value. */
export function createThrottle<T>(send: (value: T) => void, intervalMs: number, clock: ThrottleClock): Throttle<T> {
  let pending: { value: T } | null = null;
  let lastSent = -Infinity;
  let armed = false;
  /** Send the waiting value now. */
  const emit = (): void => {
    if (!pending) return;
    const { value } = pending;
    pending = null;
    lastSent = clock.now();
    send(value);
  };
  /** Start the timer for the waiting value, unless it already runs. */
  const arm = (): void => {
    if (armed) return;
    armed = true;
    clock.schedule((): void => {
      armed = false;
      if (clock.now() - lastSent >= intervalMs) emit();
      else if (pending) arm();
    }, Math.max(0, lastSent + intervalMs - clock.now()));
  };
  return {
    /** Send the value now or after the wait; a newer one takes its place. */
    push: (value: T): void => {
      pending = { value };
      if (clock.now() - lastSent >= intervalMs) emit();
      else arm();
    },
    flush: emit,
    /** Forget the waiting value. */
    cancel: (): void => {
      pending = null;
    },
  };
}
