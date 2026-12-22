// Rate limit for updates sent while dragging (M14 skeleton).
export interface ThrottleClock {
  now(): number;
  schedule(callback: () => void, delayMs: number): void;
}

export interface Throttle<T> {
  push(value: T): void;
  flush(): void;
}

/** Sends at most once per interval and never drops the last value. */
export function createThrottle<T>(_send: (value: T) => void, _intervalMs: number, _clock: ThrottleClock): Throttle<T> {
  return { push: (): void => {}, flush: (): void => {} };
}
