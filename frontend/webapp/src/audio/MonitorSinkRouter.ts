// Sends the monitor to the output the user chose, and to the default one when that cannot be opened.

/** Told which output could not be opened. */
export type SinkFallbackHandler = (requestedId: string) => void;
/** An audio context that can be sent to a chosen output; not in the DOM types yet. */
interface SinkCapableAudioContext extends AudioContext {
  setSinkId(sinkId: string): Promise<void>;
  readonly sinkId: unknown; // string, or AudioSinkInfo for { type: 'none' }
}

/** Keeps the choice of an output over contexts that come and go. */
export class MonitorSinkRouter {
  private ctx: SinkCapableAudioContext | null = null;
  private wantedId = ''; // the device the user chose; kept when it fails so later contexts retry it
  private appliedId = ''; // the device the open context actually plays on
  private failedId = ''; // last choice reported as failed; suppresses repeat fallback toasts
  private onFallback: SinkFallbackHandler | null = null;
  private queue: Promise<boolean> = Promise.resolve(true); // changes run one at a time

  /** The id of the output in use; empty for the default. */
  public getAppliedId(): string {
    return this.appliedId;
  }

  /** Set who is told when the chosen output cannot be opened. */
  public setFallbackHandler(handler: SinkFallbackHandler | null): void {
    this.onFallback = handler;
  }

  /** Send a new context to the chosen output. */
  public attach(ctx: AudioContext): Promise<boolean> {
    this.ctx = ctx as SinkCapableAudioContext;
    return this.apply();
  }

  /** The context is closed; the choice waits for the next one. */
  public detach(): void {
    this.ctx = null;
  }

  /** Choose the output; without an open context it is used by the next one. */
  public choose(sinkId: string): Promise<boolean> {
    if (sinkId !== this.wantedId) this.failedId = ''; // a new choice may report its own failure
    this.wantedId = sinkId;
    return this.apply();
  }

  /**
   * Serialized so ctx.sinkId is never stale: a pending setSinkId always finishes before the next
   * request compares against it, and the last queued request always reflects the latest choice.
   */
  private apply(): Promise<boolean> {
    /** Use the choice as it is when its turn comes. */
    const applyNow = (): Promise<boolean> => this.applyNow();
    this.queue = this.queue.then(applyNow, applyNow);
    return this.queue;
  }

  /** Send the context to the chosen output; the default when that fails. */
  private async applyNow(): Promise<boolean> {
    const ctx = this.ctx;
    if (!ctx || ctx.state === 'closed' || typeof ctx.setSinkId !== 'function') return true;
    const requested = this.wantedId;
    try {
      if (ctx.sinkId !== requested) await ctx.setSinkId(requested);
      this.appliedId = requested;
      if (this.wantedId === requested) this.failedId = '';
      return true;
    } catch {
      if (this.wantedId === requested) await this.fallBack(ctx, requested); // else a newer choice is queued behind this one
      return false;
    }
  }

  /** Use the default output and tell once that the wanted one failed. */
  private async fallBack(ctx: SinkCapableAudioContext, requested: string): Promise<void> {
    try {
      await ctx.setSinkId('');
      this.appliedId = '';
    } catch {
      /* the context keeps its previous device */
    }
    // When the user moved on meanwhile, or knows it already, nothing is told.
    if (this.wantedId !== requested || this.failedId === requested) return;
    this.failedId = requested;
    this.onFallback?.(requested);
  }
}
