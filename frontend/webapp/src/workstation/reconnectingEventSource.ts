// One server event stream: its source, and the wait before it is tried again once it was given up.
const SOURCE_CLOSED = 2; // EventSource.CLOSED: the browser will not retry by itself

/** The part of an event stream that is used here. */
export interface EventStreamSource {
  readonly readyState: number;
  onopen: ((ev: Event) => unknown) | null;
  onerror: ((ev: Event) => unknown) | null;
  addEventListener(type: string, listener: (ev: Event) => void): void;
  close(): void;
}

/** Stream and timers, given from outside. */
export interface EventStreamDeps {
  openSource(url: string): EventStreamSource | null;
  setTimer(run: () => void, delayMs: number): number;
  clearTimer(id: number): void;
}

/** Where to listen, and how long to wait before trying again. */
export interface EventStreamAddress {
  url: string;
  eventName: string;
  retryMs: number;
}

/** Hears what happens on the stream. */
export interface EventStreamListener {
  opened(): void;
  received(raw: string): void;
  /** True to give this connection up and try again later; false to leave it to the browser. */
  failed(isClosedForGood: boolean): boolean;
  /** The wait is over. */
  retry(): void;
}

/** The browser's own event stream and timers. */
export const BROWSER_EVENT_STREAM_DEPS: EventStreamDeps = {
  /** Open the event stream; null where the browser has none. */
  openSource: (url) => (typeof EventSource === 'undefined' ? null : new EventSource(url)),
  /** Run once after the delay. */
  setTimer: (run, delayMs) => window.setTimeout(run, delayMs),
  /** Drop a waiting run. */
  clearTimer: (id) => window.clearTimeout(id),
};

/** Keeps at most one source open and at most one retry waiting. */
export class ReconnectingEventSource {
  private readonly address: EventStreamAddress;
  private readonly deps: EventStreamDeps;
  private readonly listener: EventStreamListener;
  private source: EventStreamSource | null = null;
  private retryTimer: number | null = null;

  /** The stream and the timers come from outside, so that tests can replace them. */
  public constructor(address: EventStreamAddress, deps: EventStreamDeps, listener: EventStreamListener) {
    this.address = address;
    this.deps = deps;
    this.listener = listener;
  }

  /** Connect anew; false where no stream can be opened. */
  public open(): boolean {
    this.close();
    const source = this.deps.openSource(this.address.url);
    if (!source) return false;
    this.source = source;
    source.onopen = () => {
      if (source === this.source) this.listener.opened();
    };
    source.addEventListener(this.address.eventName, (ev: Event) => {
      if (source === this.source) this.listener.received((ev as MessageEvent<string>).data);
    });
    source.onerror = () => {
      if (source !== this.source) return;
      if (this.listener.failed(source.readyState === SOURCE_CLOSED)) this.retryLater();
    };
    return true;
  }

  /** Drop the connection, late messages of it are ignored; a waiting retry stays. */
  public close(): void {
    this.source?.close();
    this.source = null;
  }

  /** Drop the connection and the waiting retry. */
  public stop(): void {
    this.close();
    this.clearRetry();
  }

  /** True while a source is open or a retry waits. */
  public isBusy(): boolean {
    return this.source !== null || this.retryTimer !== null;
  }

  /** Close now and ask for a new connection after the wait. */
  private retryLater(): void {
    this.close();
    this.clearRetry();
    this.retryTimer = this.deps.setTimer(() => {
      this.retryTimer = null;
      this.listener.retry();
    }, this.address.retryMs);
  }

  /** Forget the waiting retry. */
  private clearRetry(): void {
    if (this.retryTimer !== null) this.deps.clearTimer(this.retryTimer);
    this.retryTimer = null;
  }
}
