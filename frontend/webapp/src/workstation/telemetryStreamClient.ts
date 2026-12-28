// Server-Sent-Events telemetry client (Task 4-002): one EventSource per page, closed while the tab is
// hidden, with a hand-off to the 160 ms snapshot poll after repeated failures and a periodic retry.
import { BROWSER_EVENT_STREAM_DEPS, ReconnectingEventSource, type EventStreamDeps } from './reconnectingEventSource';

export const TELEMETRY_STREAM_URL = '/api/telemetry/stream';
export const STREAM_ERROR_LIMIT = 3;
export const STREAM_RETRY_MS = 10000;
export const STREAM_EVENT_NAME = 'telemetry';

/** The wrapper of one telemetry packet. */
export interface TelemetryEnvelope {
  v: number;
  seq: number;
  t_ns: number;
  data: Record<string, unknown>;
  rta: unknown;
}

/** Takes one telemetry packet. */
export type TelemetryPacketHandler = (packet: Record<string, unknown>) => void;

/** Receives the live values of the app as an event stream. */
export class TelemetryStreamClient {
  private readonly connection: ReconnectingEventSource;
  private onPacket: TelemetryPacketHandler | null = null;
  private onFallback: (() => void) | null = null;
  private errors = 0;
  private connected = false;
  private running = false;
  /** Close the stream while the page is hidden and open it again after. */
  private readonly onVisibility = (): void => {
    if (!this.running) return;
    if (document.hidden) this.closeSource();
    else if (!this.connection.isBusy()) this.connection.open();
  };

  /** The stream and the timers come from outside, so that tests can replace them. */
  public constructor(deps: EventStreamDeps = BROWSER_EVENT_STREAM_DEPS) {
    this.connection = new ReconnectingEventSource(
      { url: TELEMETRY_STREAM_URL, eventName: STREAM_EVENT_NAME, retryMs: STREAM_RETRY_MS },
      deps,
      {
        /** An open stream alone says nothing; packets do. */
        opened: () => {},
        received: (raw) => this.take(raw),
        failed: (isClosedForGood) => this.noteError(isClosedForGood),
        /** Open again after a fall back, unless the page is hidden or the stream was stopped. */
        retry: () => {
          if (this.running && !document.hidden) this.connection.open();
        },
      },
    );
  }

  /** Open the stream; false where the browser has no event streams. */
  public start(onPacket: TelemetryPacketHandler, onFallback: () => void): boolean {
    if (typeof EventSource === 'undefined') return false;
    this.stop();
    this.onPacket = onPacket;
    this.onFallback = onFallback;
    this.running = true;
    this.errors = 0;
    document.addEventListener('visibilitychange', this.onVisibility);
    if (!document.hidden) this.connection.open();
    return true;
  }

  /** Close the stream for good. */
  public stop(): boolean {
    this.running = false;
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.connection.stop();
    this.connected = false;
    return true;
  }

  /** True while packets can arrive. */
  public isConnected(): boolean {
    return this.connected;
  }

  /** Read one message; null when it is not a packet. */
  public static parseEnvelope(raw: string): TelemetryEnvelope | null {
    try {
      const env = JSON.parse(raw) as Partial<TelemetryEnvelope>;
      if (typeof env !== 'object' || env === null || typeof env.data !== 'object' || env.data === null) return null;
      return env as TelemetryEnvelope;
    } catch {
      return null;
    }
  }

  /** Hand one message on when it is a packet. */
  private take(raw: string): boolean {
    const env = TelemetryStreamClient.parseEnvelope(raw);
    if (env === null || this.onPacket === null) return false;
    this.errors = 0;
    this.connected = true;
    this.onPacket(env.data);
    return true;
  }

  /** Count a failure; true when the stream is given up for now, after the caller was told. */
  private noteError(isClosedForGood: boolean): boolean {
    this.connected = false;
    this.errors += 1;
    // Closed means the server refused the stream (403/503): no browser retry, so fall back at once.
    if (!isClosedForGood && this.errors < STREAM_ERROR_LIMIT) return false;
    this.errors = 0;
    if (this.onFallback !== null) this.onFallback();
    return true;
  }

  /** Close the open stream. */
  private closeSource(): boolean {
    this.connection.close();
    this.connected = false;
    return true;
  }
}
