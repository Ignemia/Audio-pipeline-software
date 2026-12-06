export class AecEchoTestBurstPlayer {
  private audioCtx: AudioContext | null = null;
  private sourceNode: AudioBufferSourceNode | null = null;
  private playing = false;
  private onStateChange: ((playing: boolean) => void) | null = null;

  constructor(onStateChange: ((playing: boolean) => void) | null = null) {
    this.onStateChange = onStateChange;
  }

  public isPlaying(): boolean {
    return this.playing;
  }

  public async playBurst(): Promise<void> {
    await this.stop();
    const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!this.audioCtx || this.audioCtx.state === 'closed') {
      this.audioCtx = new Ctx();
    }
    if (this.audioCtx.state === 'suspended') {
      await this.audioCtx.resume();
    }
    const sr = this.audioCtx.sampleRate;
    const len = Math.floor(sr * 1.6);
    const buffer = this.audioCtx.createBuffer(1, len, sr);
    const ch = buffer.getChannelData(0);
    for (let i = 0; i < len; i++) {
      const t = i / sr;
      const env = Math.sin(Math.PI * Math.min(1, t / 0.08)) * (t > 1.45 ? (1.6 - t) / 0.15 : 1);
      const freq = 220 + (2400 - 220) * (t / 1.6);
      const noise = (Math.random() * 2 - 1) * 0.15;
      ch[i] = env * (0.35 * Math.sin(2 * Math.PI * freq * t) + noise);
    }
    const src = this.audioCtx.createBufferSource();
    src.buffer = buffer;
    src.connect(this.audioCtx.destination);
    this.playing = true;
    this.onStateChange?.(true);
    src.onended = () => {
      this.playing = false;
      this.sourceNode = null;
      this.onStateChange?.(false);
    };
    this.sourceNode = src;
    src.start();
  }

  public async stop(): Promise<void> {
    if (this.sourceNode) {
      try {
        this.sourceNode.stop();
      } catch {
        // already stopped
      }
      this.sourceNode.disconnect();
      this.sourceNode = null;
    }
    this.playing = false;
    this.onStateChange?.(false);
  }
}
