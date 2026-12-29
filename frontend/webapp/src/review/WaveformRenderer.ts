// Draws a take: mono peak envelope, middle line and playhead on a HiDPI canvas.
import { ReviewConstants } from './ReviewConstants.ts';
import { clampNumber } from '../../../shared/src/types/common.ts';

/** Draws the waveform of a track. */
export class WaveformRenderer {
  /** Draw the track, the played part in its colour; false without a canvas. */
  static draw(canvas: HTMLCanvasElement | null, audioBuffer: AudioBuffer | null, progressRatio: number, strokeColor: string): boolean {
    if (!canvas) return false;
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(1, Math.floor(canvas.clientWidth));
    const height = Math.max(1, Math.floor(canvas.clientHeight));
    if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
      canvas.width = width * dpr;
      canvas.height = height * dpr;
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
      const data = audioBuffer.getChannelData(0);
      const step = Math.max(1, Math.floor(data.length / width));
      ctx.beginPath();
      for (let x = 0; x < width; x++) {
        const start = x * step;
        const end = Math.min(data.length, start + step);
        let minVal = 1.0;
        let maxVal = -1.0;
        for (let i = start; i < end; i++) {
          const s = data[i];
          if (s < minVal) minVal = s;
          if (s > maxVal) maxVal = s;
        }
        if (minVal > maxVal) {
          minVal = 0;
          maxVal = 0;
        }
        const yTop = midY - maxVal * (height * 0.44);
        const yBot = midY - minVal * (height * 0.44);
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
