// High-pass popup curve: the response of the filter with the current settings.
import { HpfUiConstants, type HpfSlope } from '../constants/hpfUiConstants.ts';
import { HPF_THEME } from '../constants/eqTheme.ts';
import { scaleCanvas } from './canvasScale.ts';
import { hpfGainDb } from './hpfResponse.ts';

const PLOT_DECADES = Math.log10(HpfUiConstants.PLOT_MAX_HZ / HpfUiConstants.PLOT_MIN_HZ);

/** Draw the response of the high-pass over a logarithmic frequency axis. */
export function drawHpfCurve(canvas: HTMLCanvasElement | null, cutoff: number, slope: HpfSlope, q: number): void {
  const parent = canvas ? canvas.parentElement : null;
  const ctx = canvas ? canvas.getContext('2d') : null;
  if (!canvas || !parent || !ctx) return;
  const w = parent.clientWidth;
  const h = parent.clientHeight;
  scaleCanvas(canvas, ctx, w, h);
  ctx.fillStyle = HPF_THEME.background;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = HPF_THEME.curve;
  ctx.lineWidth = HpfUiConstants.CURVE_LINE_PX;
  ctx.beginPath();
  for (let x = 0; x <= w; x++) {
    const frequency = HpfUiConstants.PLOT_MIN_HZ * 10 ** ((x / w) * PLOT_DECADES);
    const gain = hpfGainDb(frequency, cutoff, slope, q);
    const y = ((HpfUiConstants.PLOT_TOP_DB - gain) / (HpfUiConstants.PLOT_TOP_DB - HpfUiConstants.PLOT_BOTTOM_DB)) * h;
    ctx.lineTo(x, y);
  }
  ctx.stroke();
  const cutoffX = (Math.log10(cutoff / HpfUiConstants.PLOT_MIN_HZ) / PLOT_DECADES) * w;
  ctx.strokeStyle = HPF_THEME.cutoffLine;
  ctx.setLineDash([HpfUiConstants.CUTOFF_DASH_PX, HpfUiConstants.CUTOFF_DASH_PX]);
  ctx.beginPath();
  ctx.moveTo(cutoffX, 0);
  ctx.lineTo(cutoffX, h);
  ctx.stroke();
}
