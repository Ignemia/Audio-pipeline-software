// The browser's event stream and timers, driven by a test.
import type { EventStreamDeps, EventStreamSource } from '../src/workstation/reconnectingEventSource.ts';

/** One opened stream. */
export class FakeEventSource implements EventStreamSource {
  /** Every stream opened, the last one at the end. */
  static opened: FakeEventSource[] = [];
  readyState = 1;
  isClosed = false;
  onopen: ((ev: Event) => unknown) | null = null;
  onerror: ((ev: Event) => unknown) | null = null;
  private readonly heard = new Map<string, (ev: Event) => void>();
  readonly url: string;

  constructor(url: string) {
    this.url = url;
    FakeEventSource.opened.push(this);
  }

  addEventListener(type: string, listener: (ev: Event) => void): void {
    this.heard.set(type, listener);
  }

  close(): void {
    this.isClosed = true;
  }

  /** The server sends one message. */
  send(type: string, raw: string): void {
    this.heard.get(type)?.({ data: raw } as MessageEvent<string>);
  }

  /** The connection breaks; for good when the server refused it. */
  fail(isForGood = false): void {
    if (isForGood) this.readyState = 2;
    this.onerror?.({} as Event);
  }
}

/** The stream opened last. */
export function lastSource(): FakeEventSource {
  const source = FakeEventSource.opened.at(-1);
  if (!source) throw new Error('no stream was opened');
  return source;
}

/** Timers that wait until the test runs them. */
export class FakeTimers {
  readonly waiting = new Map<number, { run: () => void; delayMs: number }>();
  private lastId = 0;

  /** Keep a run; its number is never 0. */
  readonly set = (run: () => void, delayMs: number): number => {
    this.lastId += 1;
    this.waiting.set(this.lastId, { run, delayMs });
    return this.lastId;
  };

  /** Drop a run. */
  readonly clear = (id: number): void => {
    this.waiting.delete(id);
  };

  /** The delays that are waited for, in order. */
  delays(): number[] {
    return [...this.waiting.values()].map(({ delayMs }) => delayMs);
  }

  /** The waits with this delay are over; `isOnce` drops them. */
  elapse(delayMs: number, isOnce = true): void {
    for (const [id, timer] of [...this.waiting]) {
      if (timer.delayMs !== delayMs) continue;
      if (isOnce) this.waiting.delete(id);
      timer.run();
    }
  }
}

/** The stream and the timers of a client under test. */
export function fakeStreamDeps(timers: FakeTimers): EventStreamDeps {
  return { openSource: (url) => new FakeEventSource(url), setTimer: timers.set, clearTimer: timers.clear };
}
