// The two audio players without sound: they remember what they were told, as the real ones do.
// appHarness.ts puts them in the place of the real players. A test that needs the real ones imports
// them from ../src/audio directly.

/** What the page asked of the players since the last resetPlayers, in order. */
export const playerCalls: string[] = [];

/** Lets a test make the next calls fail. */
export const playerFaults = { cannotStart: '', badSink: '' };

/** The live monitor. */
export class BrowserAudioMonitorPlayer {
  private active = false;
  private sinkId = '';
  private onSinkFallback: ((sinkId: string) => void) | null = null;
  private onStreamEnded: ((reason: string) => void) | null = null;

  setEngineBufferSize(samples: number): boolean {
    playerCalls.push(`buffer ${samples}`);
    return Number.isFinite(samples) && samples > 0;
  }

  isPlaying(): boolean {
    return this.active;
  }

  getOutputDevice(): string {
    return this.sinkId;
  }

  setSinkFallbackHandler(handler: ((sinkId: string) => void) | null): boolean {
    this.onSinkFallback = handler;
    return true;
  }

  async setOutputDevice(sinkId: string): Promise<boolean> {
    playerCalls.push(`sink ${sinkId || 'default'}`);
    const isOpen = !sinkId || sinkId !== playerFaults.badSink;
    this.sinkId = isOpen ? sinkId : '';
    if (!isOpen) this.onSinkFallback?.(sinkId);
    return isOpen;
  }

  async prepareAudioContext(): Promise<boolean> {
    playerCalls.push('prepare');
    return true;
  }

  async start(streamUrl: string, onStreamEnded: ((reason: string) => void) | null = null): Promise<boolean> {
    playerCalls.push(`start ${streamUrl}`);
    if (playerFaults.cannotStart) throw new Error(playerFaults.cannotStart);
    this.active = true;
    this.onStreamEnded = onStreamEnded;
    return true;
  }

  async stop(): Promise<boolean> {
    playerCalls.push('stop');
    this.active = false;
    this.onStreamEnded = null;
    return true;
  }

  /** For a test: the stream ends by itself, as when the app goes away. */
  endStream(reason: string): void {
    const told = this.onStreamEnded;
    this.active = false;
    told?.(reason);
  }
}

/** The echo test. */
export class AecEchoTestBurstPlayer {
  private active = false;
  private readonly host: { onBurstStateChange(playing: boolean): void };

  constructor(host: { onBurstStateChange(playing: boolean): void }) {
    this.host = host;
  }

  isPlaying(): boolean {
    return this.active;
  }

  async toggle(): Promise<boolean> {
    if (!this.active) return this.play();
    await this.stop();
    return false;
  }

  async play(): Promise<boolean> {
    playerCalls.push('burst');
    this.active = true;
    this.host.onBurstStateChange(true);
    return true;
  }

  async stop(): Promise<boolean> {
    this.active = false;
    this.host.onBurstStateChange(false);
    return true;
  }
}

/** For the start of a test: nothing asked and nothing broken. */
export function resetPlayers(): void {
  playerCalls.length = 0;
  Object.assign(playerFaults, { cannotStart: '', badSink: '' });
}
