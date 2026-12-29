// Draws a take: mono peak envelope, middle line and playhead on a HiDPI canvas.
import { ReviewConstants } from './ReviewConstants.ts';
import { clampNumber } from '../../../shared/src/types/common.ts';

/** The lowest and highest sample behind each pixel of a width. */
interface Envelope {
  width: number;
  lows: Float32Array;
  highs: Float32Array;
}

/** Draws the waveform of a track. */
export class WaveformRenderer {
  /** The envelope drawn last of each track; it goes with the track. */
  private static readonly envelopes = new WeakMap<AudioBuffer, Envelope>();

  /** The envelope of a track at this width; the samples are read only when track or width are new. */
  private static envelopeOf(audioBuffer: AudioBuffer, width: number): Envelope {
    const known = WaveformRenderer.envelopes.get(audioBuffer);
    if (known?.width === width) return known;
    const samples = audioBuffer.getChannelData(0);
    const step = Math.max(1, Math.floor(samples.length / width));
    const envelope = { width, lows: new Float32Array(width), highs: new Float32Array(width) };
    for (let x = 0; x < width; x++) {
      const end = Math.min(samples.length, (x + 1) * step);
      let low = 1.0;
      let high = -1.0;
      for (let i = x * step; i < end; i++) {
        const sample = samples[i];
        if (sample < low) low = sample;
        if (sample > high) high = sample;
      }
      if (low > high) continue; // past the end of a short track: silence
      envelope.lows[x] = low;
      envelope.highs[x] = high;
    }
    WaveformRenderer.envelopes.set(audioBuffer, envelope);
    return envelope;
  }

  /** Draw the track, the played part in its colour; false without a canvas. */
  static draw(canvas: HTMLCanvasElement | null, audioBuffer: AudioBuffer | null, progressRatio: number, strokeColor: string): boolean {
    if (!canvas) return false;
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(1, Math.floor(canvas.clientWidth));
    const height = Math.max(1, Math.floor(canvas.clientHeight));
    const pixelWidth = Math.round(width * dpr); // a canvas has whole pixels, also at a scale such as 125 %
    const pixelHeight = Math.round(height * dpr);
    if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
      canvas.width = pixelWidth;
      canvas.height = pixelHeight;
    }
    const ctx = canvas.getContext('2d');
    if (!ctx) return false;
    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, width, height);
    ctx.strokeStyle = ReviewConstants.COLOR_GRID;
    ctx.lineWidth = 1;
    const midY = height * 0.5;
    const lineY = Math.round(midY) + 0.5;
    ctx.beginPath();
    ctx.moveTo(0, lineY);
    ctx.lineTo(width, lineY);
    ctx.stroke();
    if (audioBuffer && audioBuffer.length > 0) {
      const { lows, highs } = WaveformRenderer.envelopeOf(audioBuffer, width);
      ctx.beginPath();
      for (let x = 0; x < width; x++) {
        const yTop = midY - highs[x] * (height * 0.44);
        const yBot = midY - lows[x] * (height * 0.44);
        ctx.moveTo(x + 0.5, yTop);
        ctx.lineTo(x + 0.5, Math.max(yTop + 1, yBot));
      }
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = 1.1;
      ctx.stroke();
      const playX = clampNumber(progressRatio * width, 0, width);
      ctx.strokeStyle = ReviewConstants.COLOR_PLAYHEAD;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(playX, 0);
      ctx.lineTo(playX, height);
      ctx.stroke();
    }
    ctx.restore();
    return true;
  }
}
