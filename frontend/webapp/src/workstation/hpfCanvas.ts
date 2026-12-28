// High-pass popup curve sketch.
import { HPF_THEME } from './eqTheme.ts';

export function drawHpfCurve(canvas: HTMLCanvasElement | null, cutoff = 85): void {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return;
  const w = parent.clientWidth;
  const h = parent.clientHeight;
  canvas.width = w;
  canvas.height = h;
  ctx.fillStyle = HPF_THEME.background;
  ctx.fillRect(0, 0, w, h);
  const cx = (cutoff / 300) * (w * 0.7) + 20;
  ctx.strokeStyle = HPF_THEME.curve;
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.moveTo(0, h - 8);
  ctx.quadraticCurveTo(cx - 20, h - 10, cx, 30);
  ctx.lineTo(w, 30);
  ctx.stroke();
  ctx.strokeStyle = HPF_THEME.cutoffLine;
  ctx.setLineDash([3, 3]);
  ctx.beginPath();
  ctx.moveTo(cx, 0);
  ctx.lineTo(cx, h);
  ctx.stroke();
}
